'use strict';

const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

const frontend = process.argv[2];
const ts = require(process.argv[3]);

function merge(target, ...sources) {
  for (const source of sources) {
    for (const [key, value] of Object.entries(source || {})) {
      if (value && typeof value === 'object' && !Array.isArray(value)) {
        target[key] = merge({}, target[key], value);
      } else {
        target[key] = value;
      }
    }
  }
  return target;
}

function loadConfig(filename, env) {
  const source = fs.readFileSync(filename, 'utf8');

  const result = ts.transpileModule(source, {
    compilerOptions: {
      target: ts.ScriptTarget.ES2020,
      module: ts.ModuleKind.CommonJS,
      esModuleInterop: true
    },
    reportDiagnostics: true
  });

  const errors = (result.diagnostics || []).filter(
    d => d.category === ts.DiagnosticCategory.Error
  );

  assert.equal(errors.length, 0, 'Configuration transpilation failed');

  const mod = { exports: {} };

  const fakeRequire = name => {
    if (name === '@tarojs/cli') {
      return { defineConfig: value => value };
    }

    if (name === 'tsconfig-paths-webpack-plugin') {
      return class TsconfigPathsPlugin {};
    }

    if (name === './dev' || name === './prod') {
      return loadConfig(
        path.resolve(path.dirname(filename), name + '.ts'),
        env
      );
    }

    throw new Error('Unexpected configuration import: ' + name);
  };

  vm.runInNewContext(result.outputText, {
    module: mod,
    exports: mod.exports,
    require: fakeRequire,
    process: { env },
    __dirname: path.dirname(filename),
    console
  }, { filename, timeout: 5000 });

  return mod.exports;
}

async function configure(mode, url, command = 'build') {
  const env = { NODE_ENV: mode };

  if (url !== undefined) {
    env.TARO_APP_API_BASE_URL = url;
  }

  const loaded = loadConfig(
    path.join(frontend, 'config/index.ts'),
    env
  );

  assert.equal(typeof loaded.default, 'function');

  return await loaded.default(merge, { command, mode });
}

async function main() {
  const endpoint = 'https://btwn.example.invalid';

  const cases = [
    ['production missing API rejected', async () => {
      await assert.rejects(
        configure('production', undefined),
        /TARO_APP_API_BASE_URL is required/
      );
    }],

    ['development missing API rejected', async () => {
      await assert.rejects(
        configure('development', undefined),
        /TARO_APP_API_BASE_URL is required/
      );
    }],

    ['empty API rejected', async () => {
      await assert.rejects(
        configure('production', ''),
        /TARO_APP_API_BASE_URL is required/
      );
    }],

    ['whitespace API rejected', async () => {
      await assert.rejects(
        configure('production', '   '),
        /TARO_APP_API_BASE_URL is required/
      );
    }],

    ['production API static substitution', async () => {
      const config = await configure('production', endpoint);

      assert.equal(
        config.env.TARO_APP_API_BASE_URL,
        JSON.stringify(endpoint)
      );
    }],

    ['development API static substitution', async () => {
      const config = await configure('development', endpoint);

      assert.equal(
        config.env.TARO_APP_API_BASE_URL,
        JSON.stringify(endpoint)
      );
    }],

    ['configuration output and source preserved', async () => {
      const config = await configure('production', endpoint);

      assert.equal(config.sourceRoot, 'src');
      assert.equal(config.outputRoot, 'dist');
      assert.equal(config.framework, 'react');
      assert.equal(config.compiler, 'webpack5');
    }]
  ];

  for (const [name, fn] of cases) {
    await fn();
    console.log('PASS: ' + name);
  }

  console.log('BUILD_CONFIG_UNIT_PASS: ' + cases.length + '/' + cases.length);
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});

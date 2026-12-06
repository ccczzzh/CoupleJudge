'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');
const webpack = require('webpack');
const os = require('node:os');
const configSource = fs.readFileSync(path.join(__dirname, '../config/index.ts'), 'utf8');
const compiled = ts.transpileModule(configSource, { compilerOptions: {
  module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2017
}}).outputText;
async function config(mode, url) {
  const module = { exports: {} };
  vm.runInNewContext(compiled, { module, exports: module.exports,
    process: { env: { NODE_ENV: mode, TARO_APP_API_BASE_URL: url } },
    require: name => {
      if (name === '@tarojs/cli') return { defineConfig: fn => fn };
      if (name === 'tsconfig-paths-webpack-plugin') return { default: class {} };
      if (name === './dev' || name === './prod') return { default: {} };
      throw Error('Unexpected import: ' + name);
    }
  });
  return module.exports.default(Object.assign, { command: 'build', mode });
}
for (const mode of ['development', 'production']) {
  test(`${mode}: missing or empty API configuration rejects build`, async () => {
    for (const value of [undefined, '', '   ']) {
      await assert.rejects(config(mode, value), /TARO_APP_API_BASE_URL is required/);
    }
  });
  test(`${mode}: configured API reference executes without process after DefinePlugin`, async () => {
    const url = 'https://example.invalid';
    const result = await config(mode, url);
    assert.equal(result.env.TARO_APP_API_BASE_URL, JSON.stringify(url));
    const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'btwn-env-test-'));
    const api = fs.readFileSync(path.join(__dirname, '../src/services/api-config.ts'), 'utf8');
    fs.writeFileSync(path.join(temp, 'entry.js'), ts.transpileModule(api, {
      compilerOptions: { module: ts.ModuleKind.CommonJS }
    }).outputText);
    // Use the installed Taro DefinePlugin factory, including its process.env mapping.
    const MiniWebpackPlugin = require('@tarojs/webpack5-runner/dist/webpack/MiniWebpackPlugin').MiniWebpackPlugin;
    const definition = MiniWebpackPlugin.prototype.getDefinePlugin.call({ combination: { config: result } });
    const compiler = webpack({ mode, target: 'web', entry: path.join(temp, 'entry.js'),
      output: { path: temp, filename: 'bundle.js', library: { type: 'commonjs2' } },
      plugins: [new definition.plugin(...definition.args)]
    });
    await new Promise((resolve, reject) => compiler.run((err, stats) => {
      compiler.close(closeErr => err || closeErr || stats.hasErrors()
        ? reject(err || closeErr || Error(stats.toString({ all: false, errors: true }))) : resolve());
    }));
    const bundle = fs.readFileSync(path.join(temp, 'bundle.js'), 'utf8');
    const module = { exports: {} };
    vm.runInNewContext(bundle, { module, exports: module.exports });
    assert.equal(module.exports.API_BASE_URL, url);
  });
}

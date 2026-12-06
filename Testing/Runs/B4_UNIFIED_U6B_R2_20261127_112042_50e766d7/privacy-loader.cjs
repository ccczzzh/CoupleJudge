
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require(process.env.BTWN_TYPESCRIPT);

module.exports = function loadPrivacy() {
  const cache = new Map();

  function load(name) {
    if (cache.has(name)) return cache.get(name);

    const filename = path.join(
      process.env.BTWN_FRONTEND,
      'src/services',
      name + '.ts'
    );

    const code = ts.transpileModule(
      fs.readFileSync(filename, 'utf8'),
      {
        compilerOptions: {
          target: ts.ScriptTarget.ES2020,
          module: ts.ModuleKind.CommonJS
        }
      }
    ).outputText;

    const mod = { exports: {} };

    vm.runInNewContext(code, {
      module: mod,
      exports: mod.exports,
      require: dependency => {
        if (dependency === './relationship-privacy') {
          return load('relationship-privacy');
        }
        throw Error('Unexpected dependency: ' + dependency);
      }
    }, { filename, timeout: 5000 });

    cache.set(name, mod.exports);

    return mod.exports;
  }

  return {
    ...load('relationship-privacy'),
    ...load('page-privacy')
  };
};

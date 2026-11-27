'use strict';
// Explicit mode, existing Taro dotenv loading, and a fresh output directory on every run.
// Run from frontend: node scripts/build-weapp-isolated.cjs development
const fs = require('node:fs');
const path = require('node:path');
const { Config } = require('@tarojs/service');
const mode = process.argv[2];
if (!['development', 'production'].includes(mode)) {
  throw new Error('Usage: node scripts/build-weapp-isolated.cjs <development|production>');
}
const root = path.resolve(__dirname, '..');
process.chdir(root);
process.env.NODE_ENV = mode;
const originalInit = Config.prototype.init;
Config.prototype.init = async function (...args) {
  await originalInit.apply(this, args);
  if (!this.isInitSuccess) throw new Error('Build configuration failed; no output generated.');
  fs.mkdirSync(path.join(root, 'dist'), { recursive: true });
  const output = fs.mkdtempSync(path.join(root, 'dist', 'runtime-fix-'));
  this.initialConfig.outputRoot = path.relative(root, output).replace(/\\/g, '/');
  console.log('BUILD_MODE=' + mode);
  console.log('NEW_BUILD_PATH=' + output);
};
process.argv = [process.execPath, require.resolve('@tarojs/cli/bin/taro'),
  'build', '--type', 'weapp', '--env', mode, '--mode', mode];
require('@tarojs/cli/bin/taro');

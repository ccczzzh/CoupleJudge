
module.exports = {
  presets: [
    ['taro', {
      framework: 'react',
      ts: true,
      compiler: 'webpack5',

      // 强制转换微信真机调试可能无法识别的语法
      include: [
        '@babel/plugin-transform-optional-chaining',
        '@babel/plugin-transform-nullish-coalescing-operator',
        '@babel/plugin-transform-numeric-separator'
      ]
    }]
  ]
}

// 之间 BTWN：沿用原有页面路径、路由和 TabBar 图标，仅更新导航标题。
export default defineAppConfig({
  pages: [
    'pages/index/index',
    'pages/decisions/index',
    'pages/love-bank/index',
    'pages/profile/index',
    'pages/couple-link/index',
    'pages/decision-invite/index',
    'pages/my-proposal/index',
    'pages/decision-recommendation/index',
    'pages/decision-outcome/index'
  ],

  window: {
    backgroundTextStyle: 'light',
    navigationBarBackgroundColor: '#FFFFFF',
    navigationBarTitleText: '之间',
    navigationBarTextStyle: 'black'
  },

  tabBar: {
    color: '#96A0B4',
    selectedColor: '#648FE3',
    backgroundColor: '#FFFFFF',
    borderStyle: 'white',
    list: [
      {
        pagePath: 'pages/index/index',
        text: '首页',
        iconPath: 'assets/tabbar/home-off.png',
        selectedIconPath: 'assets/tabbar/home-on.png'
      },
      {
        pagePath: 'pages/decisions/index',
        text: '决策',
        iconPath: 'assets/tabbar/decisions-off.png',
        selectedIconPath: 'assets/tabbar/decisions-on.png'
      },
      {
        pagePath: 'pages/love-bank/index',
        text: '爱情银行',
        iconPath: 'assets/tabbar/love-bank-off.png',
        selectedIconPath: 'assets/tabbar/love-bank-on.png'
      },
      {
        pagePath: 'pages/profile/index',
        text: '我的',
        iconPath: 'assets/tabbar/profile-off.png',
        selectedIconPath: 'assets/tabbar/profile-on.png'
      }
    ]
  }
})

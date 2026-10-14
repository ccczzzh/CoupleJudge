import Taro from '@tarojs/taro'
import { View, Text, Image } from '@tarojs/components'
import logo from '../../assets/couplejudge-logo.png'
import './index.scss'

export default function Index() {
  const comingSoon = () => {
    Taro.showToast({
      title: '功能将在后续步骤接入',
      icon: 'none'
    })
  }

  return (
    <View className='home'>
      <View className='home-content'>

        <View className='header'>
          <View className='brand-icon'>
			  <Image
				className='brand-logo'
				src={logo}
				mode='aspectFill'
			  />
		  </View>
          <View>
            <Text className='brand-name'>更连接</Text>
            <Text className='brand-en'>CoupleJudge</Text>
          </View>
        </View>

        <View className='hero'>
          <Text className='hero-label'>WELCOME TO OUR SPACE</Text>
          <Text className='hero-title'>
            每一次选择，{'\n'}都让我们更靠近。
          </Text>
          <Text className='hero-desc'>
            不是为了分出输赢，{'\n'}
            而是为了更懂彼此。
          </Text>
          <View className='hero-heart'>
            <Text>♡</Text>
          </View>
        </View>

        <View className='couple-status'>
          <View className='status-dot' />
          <Text>尚未绑定伴侣</Text>
          <Text
			  className='status-link'
			  onClick={() => {
				Taro.navigateTo({
				  url: '/pages/couple-link/index'
				})
			  }}
		  >
			  去连接 →
		  </Text>
        </View>

        <View className='section-heading'>
          <Text>今天，我们一起决定</Text>
        </View>

        <View
		  className='primary-button'
		  onClick={() => {
			Taro.switchTab({
			  url: '/pages/decisions/index'
			})
		  }}
		>
          <Text className='primary-icon'>＋</Text>
          <View>
            <Text className='primary-title'>发起共同决策</Text>
            <Text className='primary-desc'>说出想法，一起寻找答案</Text>
          </View>
          <Text className='primary-arrow'>→</Text>
        </View>

        <View className='feature-row'>
          <View className='feature-card love-card' onClick={comingSoon}>
            <Text className='feature-icon'>♡</Text>
            <Text className='feature-title'>爱情银行</Text>
            <Text className='feature-desc'>看见彼此的支持</Text>
          </View>

          <View className='feature-card history-card' onClick={comingSoon}>
            <Text className='feature-icon'>◷</Text>
            <Text className='feature-title'>决策记录</Text>
            <Text className='feature-desc'>珍藏共同的选择</Text>
          </View>
        </View>

        <Text className='footer'>
          更连接 · 让理解比输赢更重要
        </Text>

      </View>
    </View>
  )
}
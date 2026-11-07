import { View, Text } from '@tarojs/components'
import { withSessionPage } from '../../components/session-page'

console.log('[BTWN_HOC_PROBE] module loaded')

function TestPage() {
  console.log('[BTWN_HOC_PROBE] private page rendered')

  return (
    <View style={{ padding: '40px' }}>
      <Text>BTWN_HOC_PRIVATE_VIEW</Text>
    </View>
  )
}

export default withSessionPage(TestPage)
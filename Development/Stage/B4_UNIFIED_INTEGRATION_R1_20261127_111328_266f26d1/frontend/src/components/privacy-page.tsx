import { ComponentType, useLayoutEffect, useRef, useState } from 'react'
import { useDidHide, useDidShow } from '@tarojs/taro'
import { View, Text, Button } from '@tarojs/components'
import { relationshipPrivacy } from '../services/relationship-privacy'
import { PagePrivacyLease } from '../services/page-privacy'

export type PrivacyPageProps = { guard: PagePrivacyLease }
/** Every old component instance is discarded, not merely visually hidden. */
export function privacyPage(Content: ComponentType<PrivacyPageProps>) {
  return function ProtectedPage() {
    const visible = useRef(true)
    const initial = useRef<PagePrivacyLease | null>(null)
    if (!initial.current) initial.current = new PagePrivacyLease()
    const active = useRef<PagePrivacyLease | null>(initial.current)
    const [lease, setLease] = useState<PagePrivacyLease | null>(initial.current)
    const replace = (allow: boolean) => {
      active.current?.close()
      active.current = allow ? new PagePrivacyLease() : null
      setLease(active.current)
    }
    useLayoutEffect(() => {
      let previous = relationshipPrivacy.ticket()
      const invalidate = () => {
        const next = relationshipPrivacy.ticket()
        // Do not auto-loop if an already unknown relationship probe failed again.
        const changed = previous.session !== next.session || previous.relation !== null || next.relation !== null
        previous = next
        replace(visible.current && changed)
      }
      const unsubscribe = relationshipPrivacy.subscribe(invalidate)
      if (active.current && !active.current.current()) invalidate()
      return () => { unsubscribe(); active.current?.close() }
    }, [])
    useDidHide(() => { visible.current = false; replace(false) })
    useDidShow(() => { visible.current = true; if (!active.current?.current()) replace(true) })
    if (!lease || !lease.current()) return <View style={{padding:'24px'}}><Text>页面已清理，请重新读取当前状态。</Text><Button onClick={() => { if (visible.current) replace(true) }}>重新查看</Button></View>
    // Unique epoch or fresh lease on every remount, including hide/show at same epoch.
    return <Content key={lease.epoch + ':' + leaseId(lease)} guard={lease} />
  }
}
let nextId = 0
const ids = new WeakMap<PagePrivacyLease, number>()
function leaseId(lease: PagePrivacyLease): number {
  let id = ids.get(lease)
  if (id === undefined) { id = ++nextId; ids.set(lease,id) }
  return id
}

import { createAuthClient } from '@neon/auth'
import { BetterAuthReactAdapter } from '@neon/auth/react/adapters'
import { createRealtimeClient } from '@neon/realtime/client'

export const config = __NEON_PUBLIC_CONFIG__
export const auth = config.authUrl ? createAuthClient(config.authUrl, {
  adapter: BetterAuthReactAdapter(),
}) : null
export const realtime = config.realtimeUrl ? createRealtimeClient({ url: config.realtimeUrl }) : null

export async function curriculumRequest(path, method = 'GET', expectedUserId) {
  const session = await auth.getSession()
  if (!session.data?.user || (expectedUserId && session.data.user.id !== expectedUserId)) {
    window.location.reload()
    throw new Error('Please sign in again.')
  }
  // @neon/auth 0.8.x injects set-auth-jwt into the managed session token.
  const token = session.data.session?.token
  if (session.error || !token || token.split('.').length !== 3) throw new Error('Please sign in again.')
  const response = await fetch(`${config.functionUrl}/api/v1/curriculum/${path}`, {
    method, headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) throw new Error('The curriculum service is unavailable. Please retry.')
  return response.json()
}

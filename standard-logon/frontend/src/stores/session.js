// Who is logged in, in one place every page can read.
//
// `session.user` is null when nobody is logged in. `session.ready` is false
// until we have asked Django once, so the menu and the route guard never act
// on a guess. The browser holds only the cookie; the truth lives in Django.
import { reactive } from 'vue'
import * as api from '@/api/auth.js'

export const session = reactive({ ready: false, user: null })

export async function loadSession() {
  const result = await api.getSession()
  session.user = result.user
  session.ready = true
}

export async function logIn(email, password) {
  const result = await api.logIn(email, password)
  if (result.user) session.user = result.user
  return result
}

export async function logOut() {
  await api.logOut()
  session.user = null
}

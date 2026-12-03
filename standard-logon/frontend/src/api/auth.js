// Talks to django-allauth's JSON API (mounted by Django at /api/auth/).
//
// Two things make a browser login safe, and both are set up here:
//  1. The session cookie. Django sets it when we log in and the browser sends
//     it back on every request. Our JavaScript never sees the value.
//  2. The CSRF token. Django also sets a `csrftoken` cookie. For every request
//     that changes something (POST, DELETE) we must repeat its value in an
//     X-CSRFToken header. A page on another site can make the browser send our
//     cookies, but it cannot read them, so it cannot add the header.
//     axios does the repeating for us once it knows the cookie and header names.
import axios from 'axios'

const auth = axios.create({
  baseURL: '/api/auth/browser/v1',
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
  // allauth answers 400 for a bad form and 401 for "not logged in yet", and
  // both carry useful JSON. Only a 5xx is a real failure.
  validateStatus: (status) => status < 500,
})

// GET /config makes Django set the csrftoken cookie. We do it once, before
// the first call that needs it.
let csrfReady = null
function ensureCsrf() {
  if (!csrfReady) csrfReady = auth.get('/config')
  return csrfReady
}

// allauth reports problems as {errors: [{param: 'password', message: '...'}]}.
// We turn that into {password: '...'}; a problem with no field is called `form`.
function summarise(response) {
  const body = response.data ?? {}
  const errors = {}
  for (const item of body.errors ?? []) errors[item.param ?? 'form'] = item.message
  return {
    status: response.status,
    user: body.data?.user ?? null,
    data: body.data ?? {},
    errors,
    failed: Object.keys(errors).length > 0,
  }
}

export async function getSession() {
  await ensureCsrf()
  return summarise(await auth.get('/auth/session'))
}

export async function signUp(email, password) {
  await ensureCsrf()
  return summarise(await auth.post('/auth/signup', { email, password }))
}

export async function logIn(email, password) {
  await ensureCsrf()
  return summarise(await auth.post('/auth/login', { email, password }))
}

export async function logOut() {
  await ensureCsrf()
  return summarise(await auth.delete('/auth/session'))
}

// The link in the email carries a key. Reading it first lets the page say
// which address it is about to confirm; posting it confirms the address.
export async function readVerificationKey(key) {
  await ensureCsrf()
  return summarise(
    await auth.get('/auth/email/verify', { headers: { 'X-Email-Verification-Key': key } }),
  )
}

export async function verifyEmail(key) {
  await ensureCsrf()
  return summarise(await auth.post('/auth/email/verify', { key }))
}

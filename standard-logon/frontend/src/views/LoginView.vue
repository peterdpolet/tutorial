<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { logIn } from '@/stores/session.js'

const route = useRoute()
const router = useRouter()

const email = ref('')
const password = ref('')
const errors = ref({})
const sending = ref(false)

// The guard sends people here with ?next=/the/page/they/wanted. Only a path
// on this site is followed; anything else (https://elsewhere, //elsewhere)
// could be a link that bounces a freshly logged-in person to a stranger's page.
function destination() {
  const next = route.query.next
  const onThisSite = typeof next === 'string' && next.startsWith('/') && !next.startsWith('//')
  return onThisSite ? next : '/account'
}

async function submit() {
  sending.value = true
  errors.value = {}
  try {
    const result = await logIn(email.value, password.value)
    if (result.user) {
      password.value = ''
      router.push(destination())
    } else if (result.failed) {
      errors.value = result.errors
    } else {
      // Not an error, but no user either: allauth wants another step.
      errors.value = { form: 'Please confirm your email address first. Check your inbox for the link.' }
    }
  } catch {
    errors.value = { form: 'The back end did not answer. Is Django running on port 8201?' }
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <section class="card narrow">
    <h1>Log in</h1>
    <form @submit.prevent="submit">
      <p v-if="errors.form" class="bad">{{ errors.form }}</p>

      <label for="email">Email</label>
      <input id="email" v-model="email" type="email" autocomplete="email" required />
      <p v-if="errors.email" class="bad">{{ errors.email }}</p>

      <label for="password">Password</label>
      <input id="password" v-model="password" type="password" autocomplete="current-password" required />
      <p v-if="errors.password" class="bad">{{ errors.password }}</p>

      <button type="submit" :disabled="sending">Log in</button>
      <p class="muted">New here? <RouterLink to="/register">Register</RouterLink></p>
    </form>
  </section>
</template>

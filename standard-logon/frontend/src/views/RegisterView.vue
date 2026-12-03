<script setup>
import { ref } from 'vue'
import * as api from '@/api/auth.js'

const email = ref('')
const password = ref('')
const errors = ref({})
const sending = ref(false)
const sent = ref(false)

async function submit() {
  sending.value = true
  errors.value = {}
  try {
    const result = await api.signUp(email.value, password.value)
    if (result.failed) {
      errors.value = result.errors
    } else {
      // The account exists but cannot log in until the emailed link is used.
      sent.value = true
      password.value = ''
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
    <h1>Register</h1>

    <div v-if="sent">
      <p>
        Check your email. We sent a link to <strong>{{ email }}</strong> to confirm it is yours.
        You can log in once you have used it.
      </p>
      <p class="muted">
        While developing, the email is printed in the terminal where Django is running.
      </p>
    </div>

    <form v-else @submit.prevent="submit">
      <p v-if="errors.form" class="bad">{{ errors.form }}</p>

      <label for="email">Email</label>
      <input id="email" v-model="email" type="email" autocomplete="email" required />
      <p v-if="errors.email" class="bad">{{ errors.email }}</p>

      <label for="password">Password</label>
      <input id="password" v-model="password" type="password" autocomplete="new-password" required />
      <p v-if="errors.password" class="bad">{{ errors.password }}</p>

      <button type="submit" :disabled="sending">Create account</button>
      <p class="muted">Already registered? <RouterLink to="/login">Log in</RouterLink></p>
    </form>
  </section>
</template>

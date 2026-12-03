<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import * as api from '@/api/auth.js'

const route = useRoute()
const key = route.params.key

// checking -> ready (key is good) | invalid (key is wrong or used up) -> done
const stage = ref('checking')
const email = ref('')
const failure = ref('')

onMounted(async () => {
  try {
    const result = await api.readVerificationKey(key)
    if (result.status === 200 && result.data.email) {
      email.value = result.data.email
      stage.value = 'ready'
    } else {
      stage.value = 'invalid'
    }
  } catch {
    failure.value = 'The back end did not answer. Is Django running on port 8201?'
    stage.value = 'invalid'
  }
})

// Opening the link only reads the key. Confirming is a separate click, because
// some mail programs open links in the background to scan them, and a scan
// should not be able to confirm an address on the person's behalf.
async function confirm() {
  const result = await api.verifyEmail(key)
  if (result.failed) {
    failure.value = Object.values(result.errors)[0]
    stage.value = 'invalid'
  } else {
    stage.value = 'done'
  }
}
</script>

<template>
  <section class="card narrow">
    <h1>Confirm your email</h1>
    <p v-if="stage === 'checking'">Checking the link...</p>

    <div v-else-if="stage === 'ready'">
      <p>Confirm that <strong>{{ email }}</strong> is your address?</p>
      <button @click="confirm">Confirm</button>
    </div>

    <div v-else-if="stage === 'done'">
      <p class="ok">Thank you, {{ email }} is confirmed.</p>
      <p><RouterLink to="/login">Log in</RouterLink></p>
    </div>

    <div v-else>
      <p class="bad">{{ failure || 'This link is not valid, or has already been used.' }}</p>
      <p><RouterLink to="/login">Log in</RouterLink> or <RouterLink to="/register">register again</RouterLink></p>
    </div>
  </section>
</template>

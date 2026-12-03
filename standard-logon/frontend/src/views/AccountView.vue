<script setup>
import { useRouter } from 'vue-router'
import { logOut, session } from '@/stores/session.js'

const router = useRouter()

async function leave() {
  await logOut()
  router.push('/login')
}
</script>

<template>
  <!-- v-if: on log out the user is cleared a moment before the router moves
       us away, and the page must not read an email that is no longer there. -->
  <section v-if="session.user" class="card narrow">
    <h1>Your account</h1>
    <p>Logged in as <strong>{{ session.user.email }}</strong></p>
    <button @click="leave">Log out</button>
  </section>
</template>

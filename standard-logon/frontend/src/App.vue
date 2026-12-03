<script setup>
import { computed } from 'vue'
import { menuItems } from '@/router.js'
import { session } from '@/stores/session.js'

// Everyone sees the entries with no `show`; the rest follow the login state.
const visibleItems = computed(() =>
  menuItems.filter(
    (item) => !item.show || (item.show === 'user' ? session.user : !session.user),
  ),
)
</script>

<template>
  <header class="app-header">
    <div class="inner">
      <span class="brand">Standard logon</span>
      <nav>
        <RouterLink v-for="item in visibleItems" :key="item.name" :to="item.path">
          {{ item.label }}
        </RouterLink>
      </nav>
    </div>
  </header>

  <main>
    <RouterView />
  </main>

  <footer class="app-footer">
    A tutorial template: a main menu and stub pages that each episode fills in.
  </footer>
</template>

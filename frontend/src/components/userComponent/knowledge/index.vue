<template>
  <div class="knowledge-container">
    <router-view></router-view>
  </div>
</template>

<script>
export default {
  name: "KnowledgeHome"
};
</script>

<style scoped>
.knowledge-container {
  width: 100%;
  min-height: calc(100vh - 63px);
  background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
}
</style>
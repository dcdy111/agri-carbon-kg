<template>
  <div :class="['message', message.role]">
    <div class="message-avatar">
      {{ message.role === 'user' ? '👤' : '🤖' }}
    </div>
    <div class="message-content">
      <div class="message-text">{{ message.content }}</div>
      
      <!-- 计算结果（仅 assistant 且有计算结果时显示） -->
      <ComputeResult 
        v-if="message.role === 'assistant' && message.computeResult" 
        :result="message.computeResult" 
      />
    </div>
  </div>
</template>

<script>
import ComputeResult from './ComputeResult.vue'

export default {
  name: 'ChatMessage',
  components: { ComputeResult },
  props: {
    message: Object
  }
}
</script>

<style scoped>
.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #e8eef2;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}

.message-content {
  max-width: 75%;
}

.message.user .message-content {
  background: #2d5a3b;
  color: white;
  padding: 10px 16px;
  border-radius: 18px;
  border-bottom-right-radius: 4px;
}

.message.assistant .message-content {
  background: #e8f0e8;
  padding: 10px 16px;
  border-radius: 18px;
  border-bottom-left-radius: 4px;
}

.message-text {
  line-height: 1.5;
  font-size: 14px;
}
</style>
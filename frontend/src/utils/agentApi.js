/**
 * Agent API：调用后端同步问答（与旧 mock 规则一致，便于后续替换大模型）。
 */
import axios from 'axios'
import { API_BASE } from '@/config/api.js'

export async function sendToAgent(question, files = []) {
  const fileNames =
    files && files.length > 0 ? files.map((f) => f && f.name).filter(Boolean) : []
  const { data } = await axios.post(`${API_BASE}/api/v1/agent/chat`, {
    question: question || '',
    fileNames
  })
  return {
    type: data.type || 'qa',
    content: data.content || '',
    graphData: data.graphData,
    reasoningChain: data.reasoningChain
  }
}

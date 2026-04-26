<template>
  <div class="operator-page">
    <section class="hero-panel">
      <div>
        <div class="hero-eyebrow">农业碳效算子服务</div>
        <h1>平台算子计算与记录管理</h1>
        <p>
          提供算子选择、参数录入、结果输出与计算记录管理能力。
        </p>
      </div>
      <div class="hero-stats">
        <div class="stat-card">
          <span class="stat-value">{{ operators.length }}</span>
          <span class="stat-label">可用算子</span>
        </div>
        <div class="stat-card">
          <span class="stat-value">{{ historyTotal }}</span>
          <span class="stat-label">我的记录</span>
        </div>
      </div>
    </section>

    <section class="main-grid">
      <aside class="operator-sidebar">
        <div class="sidebar-top">
          <div class="panel-title">算子导航</div>
          <el-input
            v-model="operatorSearch"
            size="small"
            clearable
            placeholder="搜索算子名称"
            prefix-icon="el-icon-search"
          />
        </div>

        <div v-loading="loadingOperators" class="operator-groups">
          <div
            v-for="group in groupedOperators"
            :key="group.name"
            class="operator-group"
          >
            <div class="group-name">{{ group.name }}</div>
            <button
              v-for="item in group.items"
              :key="item.name"
              :class="['operator-item', { active: selectedOperator && selectedOperator.name === item.name }]"
              @click="selectOperator(item)"
            >
              <span class="operator-item-name">{{ item.name }}</span>
              <span class="operator-item-desc">{{ item.shortDescription }}</span>
            </button>
          </div>

          <el-empty
            v-if="!loadingOperators && groupedOperators.length === 0"
            description="没有匹配的算子"
            :image-size="72"
          />
        </div>
      </aside>

      <div class="workspace">
        <div class="workspace-grid">
          <el-card class="workspace-card form-card" shadow="never">
            <div slot="header" class="card-header">
              <div>
                <div class="panel-title">参数输入</div>
                <div class="panel-subtitle">
                  {{ selectedOperator ? selectedOperator.description : '请选择算子' }}
                  <span v-if="editingRecordId" class="editing-inline">当前记录：{{ editingRecordId }}</span>
                </div>
              </div>
              <el-tag v-if="selectedOperator" size="small" type="success">{{ selectedOperator.category }}</el-tag>
            </div>

            <div v-if="selectedOperator">
              <div class="operator-meta">
                <div class="meta-chip">
                  <span>算子</span>
                  <strong>{{ selectedOperator.name }}</strong>
                </div>
                <div class="meta-chip">
                  <span>参数数</span>
                  <strong>{{ selectedOperator.parameters.length }}</strong>
                </div>
              </div>

              <el-form label-position="top" class="dynamic-form">
                <el-form-item
                  v-for="field in selectedOperator.parameters"
                  :key="field.name"
                  :label="field.label"
                  :required="field.required"
                >
                  <el-select
                    v-if="field.component === 'select'"
                    v-model="formValues[field.name]"
                    filterable
                    clearable
                    placeholder="请选择"
                    class="full-width"
                  >
                    <el-option
                      v-for="option in field.options"
                      :key="option"
                      :label="option"
                      :value="option"
                    />
                  </el-select>

                  <el-switch
                    v-else-if="field.component === 'switch'"
                    v-model="formValues[field.name]"
                    active-text="是"
                    inactive-text="否"
                  />

                  <el-input-number
                    v-else-if="field.component === 'number'"
                    v-model="formValues[field.name]"
                    :precision="field.type === 'integer' ? 0 : 4"
                    :step="field.type === 'integer' ? 1 : 0.1"
                    controls-position="right"
                    class="full-width"
                  />

                  <el-input
                    v-else
                    v-model="formValues[field.name]"
                    clearable
                    :placeholder="field.placeholder"
                  />

                  <div class="field-desc">{{ field.description }}</div>
                </el-form-item>
              </el-form>

              <div class="form-actions">
                <el-button v-if="editingRecordId" @click="cancelEditingRecord">退出编辑</el-button>
                <el-button @click="resetCurrentForm">重置参数</el-button>
                <el-button type="primary" :loading="calculating" @click="calculateOperator">
                  {{ calculating ? '计算中...' : (editingRecordId ? '更新记录' : '执行计算') }}
                </el-button>
              </div>
            </div>

            <el-empty
              v-else
              description="请选择算子"
              :image-size="88"
            />
          </el-card>

          <el-card class="workspace-card result-card" shadow="never">
            <div slot="header" class="card-header">
              <div>
                <div class="panel-title">结果面板</div>
                <div class="panel-subtitle">展示本次算子执行结果、公式与依据</div>
              </div>
              <el-tag v-if="resultData" size="small" type="warning">已自动入库</el-tag>
            </div>

            <div v-if="resultData" class="result-body">
              <div class="result-value-row">
                <span class="result-value">{{ formatNumber(resultData.value) }}</span>
                <span class="result-unit">{{ resultData.unit || '-' }}</span>
              </div>
              <div class="result-summary">{{ resultData.description || '暂无描述' }}</div>

              <div class="result-block">
                <div class="result-block-title">公式/过程</div>
                <pre class="result-pre">{{ resultData.formula || '暂无公式说明' }}</pre>
              </div>

              <div class="result-block">
                <div class="result-block-title">依据/解释</div>
                <div class="result-text">{{ resultData.reasoning || '暂无依据说明' }}</div>
              </div>
            </div>

            <el-empty
              v-else
              description="执行算子后显示结果"
              :image-size="88"
            />
          </el-card>
        </div>

        <el-card class="history-card" shadow="never">
          <div slot="header" class="card-header">
            <div>
              <div class="panel-title">我的计算记录</div>
              <div class="panel-subtitle">当前登录用户的算子计算记录</div>
            </div>
            <div class="history-actions">
              <el-input
                v-model="historyKeyword"
                size="small"
                clearable
                placeholder="按算子名称筛选"
                class="history-search"
                @keyup.enter.native="loadHistory(1)"
              />
              <el-button size="small" @click="loadHistory(1)">查询</el-button>
            </div>
          </div>

          <el-table
            v-loading="loadingHistory"
            :data="historyList"
            border
            stripe
            class="history-table"
            :cell-style="{ verticalAlign: 'top' }"
          >
            <el-table-column label="时间" min-width="132">
              <template slot-scope="scope">
                {{ formatDate(scope.row.createdAt) }}
              </template>
            </el-table-column>
            <el-table-column prop="operatorName" label="算子" min-width="132" />
            <el-table-column prop="category" label="分类" min-width="96" />
            <el-table-column label="结果" min-width="132">
              <template slot-scope="scope">
                {{ formatNumber(scope.row.resultValue) }} {{ scope.row.resultUnit || '' }}
              </template>
            </el-table-column>
            <el-table-column prop="summary" label="摘要" min-width="180" />
            <el-table-column label="操作" min-width="128">
              <template slot-scope="scope">
                <el-button type="text" @click="showRecordDetail(scope.row)">查看详情</el-button>
                <el-button type="text" @click="loadRecordForEdit(scope.row)">载入编辑</el-button>
                <el-button type="text" class="danger-text" @click="deleteRecord(scope.row)">删除记录</el-button>
              </template>
            </el-table-column>
          </el-table>

          <div class="history-pagination">
            <el-pagination
              background
              layout="prev, pager, next, total"
              :current-page.sync="historyPage"
              :page-size="historySize"
              :total="historyTotal"
              @current-change="loadHistory"
            />
          </div>
        </el-card>
      </div>
    </section>

    <el-dialog
      title="计算记录详情"
      :visible.sync="detailDialogVisible"
      width="720px"
    >
      <div v-if="detailRecord" class="detail-dialog">
        <div class="detail-line"><strong>算子：</strong>{{ detailRecord.operatorName }}</div>
        <div class="detail-line"><strong>分类：</strong>{{ detailRecord.category || '-' }}</div>
        <div class="detail-line"><strong>时间：</strong>{{ formatDate(detailRecord.createdAt) }}</div>
        <div class="detail-line"><strong>结果：</strong>{{ formatNumber(detailRecord.resultValue) }} {{ detailRecord.resultUnit || '' }}</div>

        <div class="detail-section">
          <div class="detail-title">输入参数</div>
          <pre class="result-pre">{{ prettyJson(detailRecord.inputParamsJson) }}</pre>
        </div>

        <div class="detail-section">
          <div class="detail-title">公式</div>
          <pre class="result-pre">{{ detailRecord.resultFormula || '暂无公式说明' }}</pre>
        </div>

        <div class="detail-section">
          <div class="detail-title">结果描述</div>
          <div class="result-text">{{ detailRecord.resultDescription || '-' }}</div>
        </div>

        <div class="detail-section">
          <div class="detail-title">依据解释</div>
          <div class="result-text">{{ detailRecord.resultReasoning || '-' }}</div>
        </div>
      </div>
      <div slot="footer" class="dialog-footer">
        <el-button @click="detailDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="loadRecordForEdit(detailRecord)">载入表单并重算</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'
import { authHeaders, clearAuthSession, hasActiveSession, isAuthError } from '@/utils/sessionAuth'

const FIELD_LABELS = {
  crop_type: '作物类型',
  yield_kg: '作物产量（kg）',
  fertilizer_type: '化肥类型',
  amount_kg: '使用量（kg）',
  area_mu: '面积（亩）',
  pesticide_cost: '农药费用（元）',
  pesticide_amount: '农药使用量（kg）',
  yield_per_mu: '单位面积产量（kg/亩）',
  fertilizer_amount: '化肥使用量（kg/亩）',
  livestock_type: '牲畜类型',
  count: '数量',
  include_enteric: '计入肠发酵',
  include_manure: '计入粪便管理',
  area_ha: '面积（公顷）',
  days: '淹水天数',
  water_type: '水分管理方式',
  land_type: '耕地类型',
  region: '区域',
  carbon_sink: '碳汇量',
  carbon_emission: '碳排放量',
  unit: '单位',
  carbon_amount: '碳量',
  source_unit: '原始单位',
  grain_yield: '籽粒产量（kg）',
  burning_ratio: '焚烧比例',
  soil_type: '土壤类型',
  soc_content: 'SOC 含量（%）',
  bulk_density: '土壤容重（g/cm³）',
  soil_depth: '土层深度（cm）',
  years: '持续年数',
  country: '国家名称',
  year: '预测年份',
  steps: '预测步数'
}

export default {
  name: 'CalculateOperatorWorkbench',
  data() {
    return {
      loadingOperators: false,
      loadingHistory: false,
      calculating: false,
      operators: [],
      operatorSearch: '',
      selectedOperatorKey: '',
      formValues: {},
      resultData: null,
      historyList: [],
      historyPage: 1,
      historySize: 8,
      historyTotal: 0,
      historyKeyword: '',
      detailDialogVisible: false,
      detailRecord: null,
      editingRecordId: null
    }
  },
  computed: {
    selectedOperator() {
      const key = this.selectedOperatorKey
      if (!key) return null
      return this.operators.find(item => item.name === key) || null
    },
    filteredOperators() {
      const keyword = (this.operatorSearch || '').trim().toLowerCase()
      if (!keyword) return this.operators
      return this.operators.filter(item => {
        const text = `${item.name} ${item.description} ${item.category}`.toLowerCase()
        return text.indexOf(keyword) !== -1
      })
    },
    groupedOperators() {
      const groups = {}
      this.filteredOperators.forEach(item => {
        if (!groups[item.category]) groups[item.category] = []
        groups[item.category].push(item)
      })
      return Object.keys(groups).map(name => ({
        name,
        items: groups[name]
      }))
    }
  },
  mounted() {
    this.bootstrap()
  },
  methods: {
    async bootstrap() {
      if (!hasActiveSession()) {
        this.$message.error('当前登录状态无效，请重新登录')
        this.redirectToLogin()
        return
      }
      await this.loadOperators()
      await this.loadHistory(1)
    },
    async loadOperators() {
      this.loadingOperators = true
      try {
        const { data } = await axios.get(`${API_BASE}${API_PATHS.AGENT_OPERATORS}`)
        const payload = data && data.data ? data.data : {}
        const operators = Array.isArray(payload.operators) ? payload.operators : []
        this.operators = operators.map(this.normalizeOperator)
        if (this.operators.length && !this.selectedOperatorKey) {
          this.selectOperator(this.operators[0])
        }
      } catch (error) {
        this.$message.error(`加载算子失败：${this.extractError(error, '请确认服务状态')}`)
      } finally {
        this.loadingOperators = false
      }
    },
    normalizeOperator(raw) {
      const params = Array.isArray(raw.parameters) ? raw.parameters : []
      const category = this.inferCategory(raw.name)
      return {
        name: raw.name,
        description: raw.description || '',
        shortDescription: raw.description || '',
        category,
        parameters: params.map(this.normalizeField)
      }
    },
    normalizeField(field) {
      const options = this.extractOptions(field.description)
      const type = field.type || 'string'
      return {
        name: field.name,
        type,
        required: !!field.required,
        description: field.description || '',
        label: FIELD_LABELS[field.name] || field.name,
        options,
        component: type === 'boolean'
          ? 'switch'
          : (options.length ? 'select' : ((type === 'number' || type === 'integer') ? 'number' : 'input')),
        placeholder: field.description || `请输入 ${field.name}`,
        defaultValue: this.buildDefaultValue(type, field.description, options)
      }
    },
    buildDefaultValue(type, description, options) {
      if (type === 'boolean') {
        return String(description || '').indexOf('默认True') !== -1
      }
      if (options && options.length) {
        return options[0]
      }
      return type === 'number' || type === 'integer' ? null : ''
    },
    extractOptions(description) {
      const text = String(description || '')
      const match = text.match(/[：:]\s*([^\n]+)$/)
      if (!match) return []
      const raw = match[1]
      const hasSeparator = raw.indexOf('/') !== -1 || raw.indexOf('、') !== -1
      if (!hasSeparator) return []
      return raw
        .split(/[\/、]/)
        .map(item => item.trim())
        .filter(Boolean)
        .filter(item => item.indexOf('默认') === -1)
    },
    inferCategory(name) {
      if (!name) return '其他'
      if (name.indexOf('系数') !== -1) return '碳效系数'
      if (name.indexOf('畜牧') !== -1 || name.indexOf('稻田') !== -1 || name.indexOf('灌溉') !== -1 || name.indexOf('土壤') !== -1 || name.indexOf('粪便') !== -1) {
        return '畜牧与土壤'
      }
      if (name.indexOf('净碳汇') !== -1 || name.indexOf('当量') !== -1) return '综合换算'
      if (name.indexOf('秸秆') !== -1 || name.indexOf('免耕') !== -1) return '生态扩展'
      if (name.indexOf('xgboost') !== -1 || name.indexOf('sarima') !== -1 || name.indexOf('GHG') !== -1 || name.indexOf('ghg') !== -1) {
        return '智能预测'
      }
      return '基础碳汇/排放'
    },
    selectOperator(operator) {
      this.selectedOperatorKey = operator.name
      this.resultData = null
      this.formValues = {}
      operator.parameters.forEach(field => {
        this.$set(this.formValues, field.name, field.defaultValue)
      })
    },
    resetCurrentForm() {
      if (!this.selectedOperator) return
      if (this.editingRecordId && this.detailRecord && this.detailRecord.id === this.editingRecordId) {
        this.loadRecordForEdit(this.detailRecord)
        return
      }
      this.selectOperator(this.selectedOperator)
    },
    cancelEditingRecord() {
      this.editingRecordId = null
      this.resetCurrentForm()
    },
    buildRequestParams() {
      if (!this.selectedOperator) return null
      const payload = {}
      for (let i = 0; i < this.selectedOperator.parameters.length; i += 1) {
        const field = this.selectedOperator.parameters[i]
        const value = this.formValues[field.name]
        if (field.required && (value === '' || value === null || value === undefined)) {
          throw new Error(`请填写：${field.label}`)
        }
        if (value === '' || value === null || value === undefined) {
          continue
        }
        if (field.type === 'number') {
          payload[field.name] = Number(value)
        } else if (field.type === 'integer') {
          payload[field.name] = parseInt(value, 10)
        } else if (field.type === 'boolean') {
          payload[field.name] = !!value
        } else {
          payload[field.name] = value
        }
      }
      return payload
    },
    async calculateOperator() {
      if (!this.selectedOperator) {
        this.$message.warning('请选择算子')
        return
      }
      let parameters = null
      try {
        parameters = this.buildRequestParams()
      } catch (error) {
        this.$message.warning(error.message || '参数不完整')
        return
      }

      this.calculating = true
      try {
        const { data } = await axios.post(`${API_BASE}${API_PATHS.AGENT_CALCULATE}`, {
          operator: this.selectedOperator.name,
          parameters
        })
        if (!data || data.success !== true || !data.data || !data.data.result) {
          throw new Error((data && data.error) || '算子执行失败')
        }
        this.resultData = data.data.result
        if (this.editingRecordId) {
          await this.updateRecord(parameters, this.resultData)
          this.$message.success('计算完成，记录已更新')
        } else {
          await this.saveRecord(parameters, this.resultData)
          this.$message.success('计算完成，记录已写入')
        }
      } catch (error) {
        this.$message.error(`执行失败：${this.extractError(error, '请检查参数或服务状态')}`)
      } finally {
        this.calculating = false
      }
    },
    buildRecordPayload(parameters, result) {
      return {
        operatorKey: this.selectedOperator.name,
        operatorName: this.selectedOperator.name,
        category: this.selectedOperator.category,
        inputParams: parameters,
        result
      }
    },
    getAuthConfig(extra = {}) {
      return {
        ...extra,
        headers: {
          ...(extra.headers || {}),
          ...authHeaders()
        }
      }
    },
    redirectToLogin() {
      clearAuthSession()
      this.$router.replace('/login').catch(() => {
        window.location.href = '/#/login'
      })
    },
    async saveRecord(parameters, result) {
      const payload = this.buildRecordPayload(parameters, result)
      const { data } = await axios.post(
        `${API_BASE}${API_PATHS.OPERATOR_RECORDS}`,
        payload,
        this.getAuthConfig()
      )
      const body = this.unwrapApiData(data)
      if (!body || body.ok !== true) {
        throw new Error((body && body.message) || '计算记录保存失败')
      }
      await this.loadHistory(1)
    },
    async updateRecord(parameters, result) {
      if (!this.editingRecordId) {
        throw new Error('缺少待更新记录')
      }
      const payload = this.buildRecordPayload(parameters, result)
      const { data } = await axios.put(
        `${API_BASE}${API_PATHS.OPERATOR_RECORDS}/${this.editingRecordId}`,
        payload,
        this.getAuthConfig()
      )
      const body = this.unwrapApiData(data)
      if (!body || body.ok !== true) {
        throw new Error((body && body.message) || '计算记录更新失败')
      }
      await this.loadHistory(this.historyPage)
      this.editingRecordId = null
    },
    async loadHistory(page) {
      if (!hasActiveSession()) return
      this.loadingHistory = true
      if (page) this.historyPage = page
      try {
        const { data } = await axios.get(`${API_BASE}${API_PATHS.OPERATOR_RECORDS}`, this.getAuthConfig({
          params: {
            operatorName: this.historyKeyword || '',
            page: this.historyPage,
            size: this.historySize
          }
        }))
        const body = this.unwrapApiData(data)
        this.historyList = Array.isArray(body.records) ? body.records : []
        this.historyTotal = Number(body.total) || 0
      } catch (error) {
        if (isAuthError(error)) {
          this.$message.error('登录已失效，请重新登录')
          this.redirectToLogin()
          return
        }
        this.$message.error(`加载记录失败：${this.extractError(error, '网络异常')}`)
      } finally {
        this.loadingHistory = false
      }
    },
    async deleteRecord(row) {
      try {
        await this.$confirm(`确认删除「${row.operatorName}」这条记录吗？`, '删除提示', {
          type: 'warning'
        })
      } catch (error) {
        return
      }

      try {
        const { data } = await axios.delete(
          `${API_BASE}${API_PATHS.OPERATOR_RECORDS}/${row.id}`,
          this.getAuthConfig()
        )
        const body = this.unwrapApiData(data)
        if (!body || body.ok !== true) {
          throw new Error((body && body.message) || '删除失败')
        }
        this.$message.success('记录已删除')
        await this.loadHistory(this.historyPage)
      } catch (error) {
        if (isAuthError(error)) {
          this.$message.error('登录已失效，请重新登录')
          this.redirectToLogin()
          return
        }
        this.$message.error(`删除失败：${this.extractError(error, '网络异常')}`)
      }
    },
    showRecordDetail(row) {
      this.detailRecord = row
      this.detailDialogVisible = true
    },
    loadRecordForEdit(row) {
      if (!row) return
      const operator = this.operators.find(item => item.name === row.operatorKey || item.name === row.operatorName)
      if (!operator) {
        this.$message.warning('当前记录对应算子不可用')
        return
      }
      const inputParams = this.parseInputParams(row.inputParamsJson)
      this.selectOperator(operator)
      operator.parameters.forEach(field => {
        const rawValue = inputParams[field.name]
        if (rawValue === undefined || rawValue === null || rawValue === '') return
        if (field.type === 'number') {
          this.$set(this.formValues, field.name, Number(rawValue))
        } else if (field.type === 'integer') {
          this.$set(this.formValues, field.name, parseInt(rawValue, 10))
        } else if (field.type === 'boolean') {
          this.$set(this.formValues, field.name, !!rawValue)
        } else {
          this.$set(this.formValues, field.name, rawValue)
        }
      })
      this.editingRecordId = row.id
      this.detailRecord = row
      this.detailDialogVisible = false
      this.resultData = {
        value: row.resultValue,
        unit: row.resultUnit,
        formula: row.resultFormula,
        description: row.resultDescription,
        reasoning: row.resultReasoning
      }
      this.$message.info(`记录 #${row.id} 已载入`)
    },
    parseInputParams(value) {
      if (!value) return {}
      if (typeof value === 'object') return value
      try {
        return JSON.parse(value)
      } catch (error) {
        return {}
      }
    },
    formatNumber(value) {
      if (value === null || value === undefined || value === '') return '-'
      const num = Number(value)
      if (!Number.isFinite(num)) return String(value)
      return num.toLocaleString('zh-CN', {
        maximumFractionDigits: 4
      })
    },
    formatDate(value) {
      if (!value) return '-'
      const text = String(value).replace('T', ' ')
      return text.length > 19 ? text.slice(0, 19) : text
    },
    prettyJson(value) {
      if (!value) return '{}'
      if (typeof value === 'string') {
        try {
          return JSON.stringify(JSON.parse(value), null, 2)
        } catch (error) {
          return value
        }
      }
      return JSON.stringify(value, null, 2)
    },
    unwrapApiData(payload) {
      if (payload && typeof payload === 'object' && Object.prototype.hasOwnProperty.call(payload, 'data') && Object.prototype.hasOwnProperty.call(payload, 'code')) {
        return payload.data || {}
      }
      return payload || {}
    },
    extractError(error, fallback) {
      return (error && error.response && error.response.data && (error.response.data.message || error.response.data.error))
        || (error && error.message)
        || fallback
    }
  }
}
</script>

<style lang="less" scoped>
.operator-page {
  padding: 24px;
  background: #f4f8f4;
  min-height: 100vh;
}

.hero-panel {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  align-items: stretch;
  padding: 28px 30px;
  border-radius: 20px;
  background: linear-gradient(135deg, #214d30, #2f6b40 58%, #4d9264);
  color: #fff;
  box-shadow: 0 18px 48px rgba(34, 77, 48, 0.16);
}

.hero-eyebrow {
  display: inline-block;
  margin-bottom: 12px;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.14);
  font-size: 12px;
  letter-spacing: 0.08em;
}

.hero-panel h1 {
  margin: 0 0 12px;
  font-size: 30px;
  line-height: 1.25;
}

.hero-panel p {
  margin: 0;
  max-width: 720px;
  color: rgba(255, 255, 255, 0.82);
  line-height: 1.7;
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(120px, 160px));
  gap: 14px;
}

.stat-card {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 18px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.16);
  backdrop-filter: blur(8px);
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
}

.stat-label {
  margin-top: 8px;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.74);
}

.main-grid {
  margin-top: 20px;
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 20px;
}

.operator-sidebar,
.history-card,
.workspace-card {
  border: 1px solid #e0ebe2;
  border-radius: 18px;
  background: #fff;
}

.operator-sidebar {
  display: flex;
  flex-direction: column;
  min-height: 760px;
  overflow: hidden;
}

.sidebar-top {
  padding: 18px;
  border-bottom: 1px solid #edf3ee;
}

.panel-title {
  font-size: 18px;
  font-weight: 700;
  color: #203c28;
}

.panel-subtitle {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.6;
  color: #718274;
}

.editing-inline {
  display: inline-block;
  margin-left: 10px;
  color: #4d8a60;
  font-weight: 600;
}

.operator-groups {
  flex: 1;
  overflow-y: auto;
  padding: 14px;
}

.operator-group + .operator-group {
  margin-top: 18px;
}

.group-name {
  margin-bottom: 10px;
  font-size: 12px;
  color: #6e836f;
  letter-spacing: 0.06em;
}

.operator-item {
  width: 100%;
  text-align: left;
  padding: 14px 14px 13px;
  border: 1px solid #e2ebe3;
  border-radius: 14px;
  background: #fafcfb;
  cursor: pointer;
  transition: all 0.2s ease;
}

.operator-item + .operator-item {
  margin-top: 10px;
}

.operator-item:hover {
  border-color: #b9d3bf;
  background: #f4faf5;
}

.operator-item.active {
  border-color: #4d8a60;
  background: linear-gradient(135deg, rgba(77, 138, 96, 0.12), rgba(77, 138, 96, 0.04));
  box-shadow: 0 10px 24px rgba(77, 138, 96, 0.12);
}

.operator-item-name {
  display: block;
  font-size: 14px;
  font-weight: 700;
  line-height: 1.45;
  color: #1d3a26;
}

.operator-item-desc {
  display: block;
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.5;
  color: #758776;
}

.workspace {
  min-width: 0;
}

.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(320px, 0.75fr);
  gap: 20px;
}

.workspace-card {
  min-height: 560px;
}

.card-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.operator-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 18px;
}

.meta-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 999px;
  background: #f3f8f4;
  color: #35533d;
  font-size: 12px;
}

.dynamic-form {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}

.full-width {
  width: 100%;
}

.field-desc {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.55;
  color: #8a9a8c;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 10px;
}

.result-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.result-value-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  padding: 18px;
  border-radius: 16px;
  background: linear-gradient(135deg, #edf7ef, #f7fbf8);
}

.result-value {
  font-size: 34px;
  font-weight: 700;
  color: #20492e;
  line-height: 1;
}

.result-unit {
  font-size: 14px;
  color: #69806f;
}

.result-summary {
  font-size: 14px;
  line-height: 1.75;
  color: #425546;
}

.result-block {
  padding: 14px 16px;
  border-radius: 14px;
  background: #f9fbf9;
  border: 1px solid #e7efea;
}

.result-block-title,
.detail-title {
  margin-bottom: 10px;
  font-size: 13px;
  font-weight: 700;
  color: #264631;
}

.result-pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: Consolas, "Microsoft YaHei", monospace;
  font-size: 12px;
  line-height: 1.7;
  color: #425546;
}

.result-text {
  font-size: 13px;
  line-height: 1.75;
  color: #425546;
}

.history-card {
  margin-top: 20px;
}

.history-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.history-search {
  width: 220px;
}

.history-table {
  width: 100%;
}

.history-table /deep/ th.el-table__cell {
  background: #f4f8f4;
  color: #425546;
  font-weight: 700;
}

.history-table /deep/ td.el-table__cell {
  color: #1f2a20;
  background: #ffffff;
}

.history-table /deep/ .cell {
  white-space: normal;
  word-break: break-word;
  line-height: 1.6;
  color: inherit;
}

.history-table /deep/ .el-table__row:hover td.el-table__cell {
  background: #f7fbf7;
}

.history-table /deep/ .el-table__row .el-button--text {
  color: #2f80ed;
  font-weight: 600;
}

.history-table /deep/ .el-table__row .danger-text {
  color: #d9534f !important;
}

.history-table /deep/ .el-table__empty-text {
  color: #6e7f72;
}

.history-table /deep/ .el-table__body td:nth-child(5) .cell {
  color: #425546;
}

.history-table /deep/ .el-table__body-wrapper {
  overflow-x: hidden !important;
}

.history-pagination {
  display: flex;
  justify-content: flex-end;
  padding-top: 18px;
}

.danger-text {
  color: #d9534f;
}

.detail-dialog {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.detail-line {
  font-size: 14px;
  color: #334a39;
}

.detail-section {
  padding: 14px 16px;
  border-radius: 14px;
  background: #f8fbf9;
  border: 1px solid #e6efe8;
}

@media (max-width: 1360px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 1180px) {
  .main-grid {
    grid-template-columns: 1fr;
  }

  .operator-sidebar {
    min-height: auto;
  }
}

@media (max-width: 900px) {
  .operator-page {
    padding: 16px;
  }

  .hero-panel {
    flex-direction: column;
  }

  .hero-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .dynamic-form {
    grid-template-columns: 1fr;
  }

  .history-actions {
    width: 100%;
    flex-wrap: wrap;
  }

  .history-search {
    width: 100%;
  }
}
</style>

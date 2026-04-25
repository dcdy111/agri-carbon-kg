<template>
  <div class="encyclopedia-page">
    <header class="page-header">
      <div class="header-copy">
        <button class="mobile-nav-btn" @click="mobileNavOpen = true">
          <span></span>
          <span></span>
          <span></span>
        </button>
        <div class="header-eyebrow">农业碳汇知识库</div>
        <h1>碳知百科</h1>
        <p>{{ pageDescription }}</p>
      </div>

      <div class="header-metrics" v-if="meta">
        <div class="metric-pill">
          <span class="metric-label">模块</span>
          <strong>{{ meta.moduleCount || (modules && modules.length) || 0 }}</strong>
        </div>
        <div class="metric-pill">
          <span class="metric-label">词条</span>
          <strong>{{ meta.totalTopics || topicCount }}</strong>
        </div>
        <div class="metric-pill">
          <span class="metric-label">更新</span>
          <strong>{{ meta.lastUpdated || '—' }}</strong>
        </div>
      </div>
    </header>

    <div class="mobile-overlay" v-if="mobileNavOpen" @click="mobileNavOpen = false"></div>

    <div class="page-shell">
      <aside class="nav-panel" :class="{ open: mobileNavOpen }">
        <div class="nav-head">
          <div>
            <div class="nav-title">词条导航</div>
            <div class="nav-hint">按模块浏览，或直接搜索概念</div>
          </div>
          <button class="nav-close" @click="mobileNavOpen = false">关闭</button>
        </div>

        <div class="search-box">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="11" cy="11" r="7"></circle>
            <path d="M20 20L17 17"></path>
          </svg>
          <input
            v-model.trim="searchQuery"
            type="text"
            placeholder="搜索碳源、碳汇、作物、政策…"
          />
        </div>

        <div class="quick-groups" v-if="modules.length">
          <button
            v-for="module in modules"
            :key="'quick-' + module.id"
            class="quick-chip"
            :style="{ '--chip-color': module.color || '#2f6a44' }"
            @click="focusModule(module)"
          >
            {{ module.title }}
          </button>
        </div>

        <div class="nav-tree">
          <div
            v-for="module in filteredModules"
            :key="module.id"
            class="module-card"
            :style="{ '--module-color': module.color || '#2f6a44' }"
          >
            <div class="module-header">
              <button class="module-toggle" @click="toggleNode(module.id)">
                <svg viewBox="0 0 24 24" :class="{ open: isOpen(module.id) }">
                  <path d="M8 10L12 14L16 10"></path>
                </svg>
              </button>
              <button
                class="module-link"
                :class="{ active: isSelected(module.articleId) }"
                @click="selectArticle(module.articleId)"
              >
                <span class="module-title">{{ module.title }}</span>
                <span class="module-desc">{{ module.description }}</span>
              </button>
            </div>

            <transition name="nav-collapse">
              <div v-if="isOpen(module.id)" class="module-body">
                <div
                  v-for="topic in module.children"
                  :key="topic.id"
                  class="tree-node"
                >
                  <div class="tree-node-row">
                    <button
                      v-if="topic.children && topic.children.length"
                      class="tree-toggle"
                      @click="toggleNode(topic.id)"
                    >
                      <svg viewBox="0 0 24 24" :class="{ open: isOpen(topic.id) }">
                        <path d="M8 10L12 14L16 10"></path>
                      </svg>
                    </button>
                    <span v-else class="tree-bullet"></span>

                    <button
                      class="tree-link"
                      :class="{ active: isSelected(topic.articleId) }"
                      @click="selectArticle(topic.articleId)"
                    >
                      <span>{{ topic.title }}</span>
                    </button>
                  </div>

                  <transition name="nav-collapse">
                    <div
                      v-if="topic.children && topic.children.length && isOpen(topic.id)"
                      class="tree-children"
                    >
                      <button
                        v-for="child in topic.children"
                        :key="child.id"
                        class="leaf-link"
                        :class="{ active: isSelected(child.articleId) }"
                        @click="selectArticle(child.articleId)"
                      >
                        {{ child.title }}
                      </button>
                    </div>
                  </transition>
                </div>
              </div>
            </transition>
          </div>
        </div>
      </aside>

      <main class="article-panel">
        <div v-if="loading" class="empty-state">
          <div class="empty-badge">载入中</div>
          <h2>正在加载碳知百科…</h2>
          <p>稍等一下，我把结构化词条和导航一起铺开。</p>
        </div>

        <template v-else-if="selectedArticle">
          <transition name="article-fade" mode="out-in">
            <div :key="selectedArticle.id" class="article-wrap">
            <div class="breadcrumb">
            <button
              v-for="crumb in selectedArticle.breadcrumbs || []"
              :key="'crumb-' + crumb.id"
              @click="selectArticle(crumb.id)"
            >
              {{ crumb.title }}
            </button>
          </div>

          <section class="hero-card">
            <div class="hero-main">
              <div class="hero-kicker">{{ selectedArticle.moduleTitle || '碳知百科' }}</div>
              <h2>{{ selectedArticle.title }}</h2>
              <p v-if="selectedArticle.subtitle" class="hero-subtitle">
                {{ selectedArticle.subtitle }}
              </p>
              <p v-if="selectedArticle.summary" class="hero-summary">
                {{ selectedArticle.summary }}
              </p>

              <div class="hero-meta">
                <span v-if="selectedArticle.difficultyLabel" class="meta-chip">
                  {{ selectedArticle.difficultyLabel }}
                </span>
                <span v-if="selectedArticle.readingTime" class="meta-chip">
                  {{ selectedArticle.readingTime }} 分钟阅读
                </span>
                <span
                  v-for="tag in selectedArticle.tags || []"
                  :key="'tag-' + tag"
                  class="meta-chip ghost"
                >
                  {{ tag }}
                </span>
              </div>
            </div>

            <div class="hero-aside" v-if="selectedArticle.heroMedia">
              <div class="hero-media-card">
                <div class="hero-media-title">配图索引</div>
                <p>{{ selectedArticle.heroMedia.description || '词条配图参考' }}</p>
                <a
                  v-if="selectedArticle.heroMedia.url || selectedArticle.heroMedia.sourceUrl"
                  :href="selectedArticle.heroMedia.sourceUrl || selectedArticle.heroMedia.url"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  查看来源
                </a>
              </div>
            </div>
          </section>

          <section class="article-body">
            <article class="content-column" ref="contentColumn">
              <section
                v-for="(block, index) in selectedArticle.contentBlocks || []"
                :id="block.id"
                :key="block.id || index"
                class="content-block"
                :class="'block-' + block.type"
              >
                <template v-if="block.type === 'definition'">
                  <div class="block-head">
                    <span class="block-kicker">定义</span>
                    <h3>{{ block.title }}</h3>
                  </div>
                  <p class="definition-text">{{ block.text }}</p>
                </template>

                <template v-else-if="block.type === 'callout'">
                  <div class="callout-box" :class="'tone-' + (block.tone || 'info')">
                    <div class="block-head compact">
                      <span class="block-kicker">提示</span>
                      <h3>{{ block.title }}</h3>
                    </div>
                    <p>{{ block.text }}</p>
                  </div>
                </template>

                <template v-else-if="block.type === 'bullet_list'">
                  <div class="block-head compact">
                    <span class="block-kicker">要点</span>
                    <h3>{{ block.title }}</h3>
                  </div>
                  <ul class="bullet-list">
                    <li v-for="item in block.items || []" :key="block.id + item">{{ item }}</li>
                  </ul>
                </template>

                <template v-else-if="block.type === 'metric_grid'">
                  <div class="block-head compact">
                    <span class="block-kicker">数据</span>
                    <h3>{{ block.title }}</h3>
                  </div>
                  <div class="metric-grid">
                    <div v-for="item in block.items || []" :key="block.id + item.label" class="metric-card">
                      <span class="metric-card-label">{{ item.label }}</span>
                      <strong>{{ item.value }}</strong>
                    </div>
                  </div>
                </template>

                <template v-else-if="block.type === 'comparison_table'">
                  <div class="block-head compact">
                    <span class="block-kicker">对比</span>
                    <h3>{{ block.title }}</h3>
                  </div>
                  <div class="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th v-for="header in normalizeTableHeaders(block)" :key="block.id + header">
                            {{ header }}
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr v-for="(row, rowIndex) in normalizeTableRows(block)" :key="block.id + rowIndex">
                          <td v-for="(cell, cellIndex) in row" :key="block.id + rowIndex + '-' + cellIndex">
                            {{ cell }}
                          </td>
                        </tr>
                        <tr v-if="!normalizeTableRows(block).length">
                          <td :colspan="Math.max(normalizeTableHeaders(block).length, 1)" class="table-empty">
                            暂无表格数据
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </template>

                <template v-else-if="block.type === 'steps'">
                  <div class="block-head compact">
                    <span class="block-kicker">展开</span>
                    <h3>{{ block.title }}</h3>
                  </div>
                  <div class="step-list">
                    <div v-for="(item, itemIndex) in block.items || []" :key="block.id + itemIndex" class="step-card">
                      <div class="step-index">{{ itemIndex + 1 }}</div>
                      <div class="step-copy">
                        <div class="step-title-line">
                          <h4>{{ item.title }}</h4>
                          <span v-if="item.meta" class="step-meta">{{ item.meta }}</span>
                        </div>
                        <p>{{ item.text }}</p>
                      </div>
                    </div>
                  </div>
                </template>

                <template v-else-if="block.type === 'image_gallery'">
                  <div class="block-head compact">
                    <span class="block-kicker">配图</span>
                    <h3>{{ block.title }}</h3>
                  </div>
                  <div class="image-grid">
                    <div v-for="(image, imgIndex) in block.images || []" :key="block.id + imgIndex" class="image-card">
                      <template v-if="isDirectImage(image.url)">
                        <el-image
                          class="image-preview"
                          :src="image.url"
                          :preview-src-list="[image.url]"
                          fit="cover"
                        />
                      </template>
                      <div v-else class="image-fallback">
                        <span>图片来源索引</span>
                      </div>
                      <div class="image-copy">
                        <h4>{{ image.description || '词条配图' }}</h4>
                        <p>{{ image.source || '外部来源' }}</p>
                        <a :href="image.sourceUrl || image.url" target="_blank" rel="noopener noreferrer">查看来源</a>
                      </div>
                    </div>
                  </div>
                </template>

                <template v-else-if="block.type === 'source_list'">
                  <div class="block-head compact">
                    <span class="block-kicker">来源</span>
                    <h3>{{ block.title }}</h3>
                  </div>
                  <div class="source-list">
                    <a
                      v-for="(item, itemIndex) in block.items || []"
                      :key="block.id + itemIndex"
                      class="source-card"
                      :href="item.url || '#'"
                      :target="item.url ? '_blank' : null"
                      :rel="item.url ? 'noopener noreferrer' : null"
                    >
                      <strong>{{ item.label }}</strong>
                      <span>{{ item.note || item.url || '无外部链接' }}</span>
                    </a>
                  </div>
                </template>

                <template v-else>
                  <div class="block-head compact">
                    <span class="block-kicker">正文</span>
                    <h3>{{ block.title }}</h3>
                  </div>
                  <p>{{ block.text }}</p>
                </template>
              </section>

              <section class="article-footer">
                <div v-if="relatedArticles.length" class="footer-section">
                  <div class="footer-title">相关词条</div>
                  <div class="related-grid">
                    <button
                      v-for="article in relatedArticles"
                      :key="'related-' + article.id"
                      class="related-card"
                      @click="selectArticle(article.id)"
                    >
                      <span class="related-module">{{ article.moduleTitle }}</span>
                      <strong>{{ article.title }}</strong>
                      <p>{{ article.summary || article.subtitle || '继续阅读该主题' }}</p>
                    </button>
                  </div>
                </div>

                <div v-if="selectedArticle.toolLinks && selectedArticle.toolLinks.length" class="footer-section">
                  <div class="footer-title">继续使用</div>
                  <div class="tool-links">
                    <button
                      v-for="tool in selectedArticle.toolLinks"
                      :key="'tool-' + tool.path"
                      class="tool-link"
                      @click="go(tool.path)"
                    >
                      <span>{{ tool.label }}</span>
                      <svg viewBox="0 0 24 24">
                        <path d="M7 17L17 7"></path>
                        <path d="M8 7H17V16"></path>
                      </svg>
                    </button>
                  </div>
                </div>
              </section>
            </article>

            <aside class="context-column">
              <div class="context-stack">
                <section v-if="selectedArticle.anchors && selectedArticle.anchors.length" class="aside-card">
                  <div class="aside-title">本文目录</div>
                  <button
                    v-for="anchor in selectedArticle.anchors"
                    :key="'anchor-' + anchor.id"
                    class="aside-link"
                    @click="jumpToAnchor(anchor.id)"
                  >
                    {{ anchor.title }}
                  </button>
                </section>

                <section v-if="selectedArticle.keyMetrics && selectedArticle.keyMetrics.length" class="aside-card">
                  <div class="aside-title">关键指标</div>
                  <div class="aside-metrics">
                    <div v-for="item in selectedArticle.keyMetrics.slice(0, 6)" :key="'metric-' + item.label" class="aside-metric">
                      <span>{{ item.label }}</span>
                      <strong>{{ item.value }}</strong>
                    </div>
                  </div>
                </section>

                <section v-if="selectedArticle.sources && selectedArticle.sources.length" class="aside-card">
                  <div class="aside-title">参考来源</div>
                  <a
                    v-for="(item, sourceIndex) in selectedArticle.sources"
                    :key="'source-' + sourceIndex"
                    class="aside-source"
                    :href="item.url || '#'"
                    :target="item.url ? '_blank' : null"
                    :rel="item.url ? 'noopener noreferrer' : null"
                  >
                    <strong>{{ item.label }}</strong>
                    <span>{{ item.note || item.url || '无外部链接' }}</span>
                  </a>
                </section>

                <section v-if="relatedArticles.length" class="aside-card">
                  <div class="aside-title">继续阅读</div>
                  <button
                    v-for="article in relatedArticles.slice(0, 4)"
                    :key="'aside-related-' + article.id"
                    class="aside-link"
                    @click="selectArticle(article.id)"
                  >
                    {{ article.title }}
                  </button>
                </section>
              </div>
            </aside>
            </section>
            </div>
          </transition>
        </template>

        <template v-else>
          <div class="empty-state">
          <div class="empty-badge">暂无内容</div>
          <h2>还没有选中词条</h2>
          <p>从左侧目录进入，或者搜索“碳源、碳汇、秸秆还田、ISO 14067”等关键词。</p>
          </div>
        </template>
      </main>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

export default {
  name: 'carbonKnowledge',
  data() {
    return {
      payload: null,
      loading: true,
      searchQuery: '',
      selectedArticleId: null,
      openMap: {},
      mobileNavOpen: false
    }
  },
  computed: {
    meta() {
      return this.payload && this.payload.meta ? this.payload.meta : null
    },
    modules() {
      return this.payload && this.payload.modules ? this.payload.modules : []
    },
    topicMap() {
      return this.payload && this.payload.topicMap ? this.payload.topicMap : {}
    },
    topicCount() {
      return this.payload && this.payload.articleIndex ? this.payload.articleIndex.length : 0
    },
    selectedArticle() {
      if (!this.selectedArticleId) return null
      return this.topicMap[this.selectedArticleId] || null
    },
    filteredModules() {
      if (!this.searchQuery) return this.modules
      return this.filterModules(this.modules, this.searchQuery)
    },
    relatedArticles() {
      if (!this.selectedArticle || !this.selectedArticle.relatedTopicIds) return []
      return this.selectedArticle.relatedTopicIds
        .map((id) => this.topicMap[id])
        .filter(Boolean)
    },
    pageDescription() {
      return this.meta && this.meta.description
        ? this.meta.description
        : '用更接近百科与文档中心的方式，组织农业碳源、碳汇、碳效与政策标准知识。'
    }
  },
  watch: {
    '$route.query.article': {
      immediate: false,
      handler(nextArticleId) {
        if (nextArticleId && nextArticleId !== this.selectedArticleId && this.topicMap[nextArticleId]) {
          this.selectArticle(nextArticleId, { syncRoute: false })
        }
      }
    },
    searchQuery(value) {
      if (!value) return
      this.expandMatchedModules(this.filteredModules)
    }
  },
  async mounted() {
    await this.loadKnowledgeBase()
  },
  methods: {
    async loadKnowledgeBase() {
      this.loading = true
      try {
        const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_CARBON_KNOWLEDGE}`)
        this.payload = data
        this.bootstrapOpenMap(data.modules || [])

        const routeArticleId = this.$route.query.article
        const defaultArticleId = routeArticleId && data.topicMap && data.topicMap[routeArticleId]
          ? routeArticleId
          : data.defaultArticleId

        if (defaultArticleId) {
          this.selectArticle(defaultArticleId, { syncRoute: !routeArticleId, preserveScroll: true })
        }
      } catch (e) {
        console.error(e)
        this.$message.error('碳知百科数据加载失败')
      } finally {
        this.loading = false
      }
    },
    bootstrapOpenMap(modules) {
      const next = {}
      modules.forEach((module, index) => {
        next[module.id] = index === 0
      })
      this.openMap = next
    },
    selectArticle(articleId, options = {}) {
      const { syncRoute = true, preserveScroll = false } = options
      if (!articleId || !this.topicMap[articleId]) return

      this.selectedArticleId = articleId
      this.ensureExpanded(articleId)
      this.mobileNavOpen = false

      if (syncRoute) {
        this.$router.replace({
          path: this.$route.path,
          query: { ...this.$route.query, article: articleId }
        }).catch(() => {})
      }

      this.$nextTick(() => {
        if (!preserveScroll) {
          window.scrollTo({ top: 0, behavior: 'smooth' })
        }
      })
    },
    ensureExpanded(articleId) {
      const article = this.topicMap[articleId]
      if (!article) return
      const next = { ...this.openMap }
      if (article.moduleId) next[article.moduleId] = true
      if (article.parentId && article.parentId !== article.moduleId) next[article.parentId] = true
      this.openMap = next
    },
    toggleNode(nodeId) {
      this.$set(this.openMap, nodeId, !this.isOpen(nodeId))
    },
    isOpen(nodeId) {
      return !!this.openMap[nodeId]
    },
    isSelected(articleId) {
      return this.selectedArticleId === articleId
    },
    focusModule(module) {
      this.$set(this.openMap, module.id, true)
      this.selectArticle(module.articleId)
    },
    filterModules(modules, query) {
      const keyword = query.toLowerCase()
      return modules
        .map((module) => {
          const children = this.filterNodes(module.children || [], keyword)
          if (this.matchesNode(module, keyword) || children.length) {
            return { ...module, children }
          }
          return null
        })
        .filter(Boolean)
    },
    filterNodes(nodes, keyword) {
      return nodes
        .map((node) => {
          const children = this.filterNodes(node.children || [], keyword)
          if (this.matchesNode(node, keyword) || children.length) {
            return { ...node, children }
          }
          return null
        })
        .filter(Boolean)
    },
    matchesNode(node, keyword) {
      const article = this.topicMap[node.articleId] || {}
      const haystack = [
        node.title,
        node.summary,
        article.subtitle,
        article.summary,
        ...(article.tags || [])
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
      return haystack.includes(keyword)
    },
    expandMatchedModules(modules) {
      const next = { ...this.openMap }
      modules.forEach((module) => {
        next[module.id] = true
        ;(module.children || []).forEach((child) => {
          if (child.children && child.children.length) next[child.id] = true
        })
      })
      this.openMap = next
    },
    jumpToAnchor(anchorId) {
      const target = document.getElementById(anchorId)
      if (!target) return
      target.scrollIntoView({ behavior: 'smooth', block: 'start' })
    },
    normalizeTableHeaders(block) {
      if (!block) return []
      if (Array.isArray(block.headers)) {
        return block.headers
          .map((item) => this.stringifyTableCell(item))
          .filter(Boolean)
      }
      if (typeof block.headers === 'string') {
        return block.headers
          .split(/[|/]/)
          .map((item) => item.trim())
          .filter(Boolean)
      }
      if (Array.isArray(block.columns)) {
        return block.columns
          .map((item) => this.stringifyTableCell(item))
          .filter(Boolean)
      }
      return []
    },
    normalizeTableRows(block) {
      if (!block || !Array.isArray(block.rows)) return []
      const headers = this.normalizeTableHeaders(block)
      return block.rows
        .map((row) => {
          if (Array.isArray(row)) {
            return row.map((cell) => this.stringifyTableCell(cell))
          }
          if (row && typeof row === 'object') {
            if (headers.length) {
              return headers.map((header) => this.stringifyTableCell(row[header]))
            }
            return Object.keys(row).map((key) => this.stringifyTableCell(row[key]))
          }
          return [this.stringifyTableCell(row)]
        })
        .filter((row) => row.some(Boolean))
    },
    stringifyTableCell(value) {
      if (value === null || value === undefined) return ''
      if (Array.isArray(value)) {
        return value
          .map((item) => this.stringifyTableCell(item))
          .filter(Boolean)
          .join(' / ')
      }
      if (typeof value === 'object') {
        return Object.values(value)
          .map((item) => this.stringifyTableCell(item))
          .filter(Boolean)
          .join(' / ')
      }
      return String(value)
    },
    go(path) {
      this.$router.push(path)
    },
    isDirectImage(url) {
      if (!url) return false
      return /\.(png|jpe?g|gif|webp|svg)$/i.test(url)
    }
  }
}
</script>

<style scoped>
.encyclopedia-page {
  --surface: #ffffff;
  --surface-soft: #f5f8f3;
  --surface-muted: #eef3ed;
  --line: #dbe6da;
  --line-strong: #bfd0bf;
  --text: #1f2f21;
  --text-soft: #5f7361;
  --brand: #28593a;
  --brand-strong: #173a24;
  --brand-soft: #e7f1e6;
  background: #edf3ea;
  min-height: calc(100vh - 63px);
  padding: 18px;
  color: var(--text);
}

.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 28px;
  background: linear-gradient(135deg, #ffffff 0%, #f4f8f1 100%);
  border: 1px solid rgba(40, 89, 58, 0.08);
  border-radius: 18px;
  box-shadow: 0 18px 40px rgba(32, 59, 41, 0.06);
}

.header-copy {
  max-width: 720px;
}

.mobile-nav-btn {
  display: none;
  width: 42px;
  height: 42px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: #fff;
  margin-bottom: 14px;
  padding: 0;
  align-items: center;
  justify-content: center;
  gap: 4px;
  flex-direction: column;
}

.mobile-nav-btn span {
  display: block;
  width: 18px;
  height: 2px;
  background: var(--brand);
  border-radius: 2px;
}

.header-eyebrow {
  font-size: 12px;
  letter-spacing: 0.12em;
  color: var(--text-soft);
  margin-bottom: 10px;
}

.page-header h1 {
  margin: 0 0 8px;
  font-size: 34px;
  line-height: 1.1;
  color: var(--brand-strong);
}

.page-header p {
  margin: 0;
  line-height: 1.7;
  color: var(--text-soft);
  max-width: 62ch;
}

.header-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(100px, 1fr));
  gap: 12px;
  min-width: 320px;
}

.metric-pill {
  padding: 14px 16px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(40, 89, 58, 0.09);
}

.metric-label {
  display: block;
  font-size: 12px;
  color: var(--text-soft);
  margin-bottom: 6px;
}

.metric-pill strong {
  font-size: 18px;
  color: var(--brand-strong);
}

.page-shell {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 18px;
  margin-top: 18px;
  align-items: start;
}

.nav-panel {
  position: sticky;
  top: 18px;
  height: calc(100vh - 116px);
  background: var(--surface);
  border: 1px solid rgba(40, 89, 58, 0.08);
  border-radius: 18px;
  box-shadow: 0 12px 32px rgba(32, 59, 41, 0.05);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.nav-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 20px 14px;
}

.nav-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--brand-strong);
}

.nav-hint {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-soft);
}

.nav-close {
  display: none;
  border: 0;
  background: transparent;
  color: var(--text-soft);
  font-size: 13px;
}

.search-box {
  margin: 0 16px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 14px;
  height: 46px;
  border-radius: 14px;
  background: var(--surface-soft);
  border: 1px solid var(--line);
}

.search-box svg {
  width: 18px;
  height: 18px;
  stroke: var(--text-soft);
  stroke-width: 1.8;
  fill: none;
}

.search-box input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 14px;
  color: var(--text);
}

.quick-groups {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 16px;
}

.quick-chip {
  padding: 8px 12px;
  border-radius: 999px;
  border: 1px solid rgba(40, 89, 58, 0.12);
  background: color-mix(in srgb, var(--chip-color) 10%, white 90%);
  color: var(--brand-strong);
  font-size: 12px;
  cursor: pointer;
}

.nav-tree {
  flex: 1;
  overflow-y: auto;
  padding: 0 12px 14px;
}

.module-card {
  background: linear-gradient(180deg, rgba(255,255,255,0.98) 0%, rgba(246,249,245,0.98) 100%);
  border: 1px solid rgba(40, 89, 58, 0.07);
  border-radius: 16px;
  margin-bottom: 12px;
  overflow: hidden;
}

.module-header,
.tree-node-row {
  display: flex;
  align-items: flex-start;
}

.module-toggle,
.tree-toggle {
  width: 40px;
  height: 40px;
  border: 0;
  background: transparent;
  flex-shrink: 0;
  cursor: pointer;
}

.module-toggle svg,
.tree-toggle svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: var(--module-color, var(--brand));
  stroke-width: 1.8;
  transition: transform 0.2s ease;
}

.module-toggle svg.open,
.tree-toggle svg.open {
  transform: rotate(180deg);
}

.module-link,
.tree-link,
.leaf-link,
.related-card,
.tool-link,
.breadcrumb button,
.aside-link {
  border: 0;
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.module-link {
  flex: 1;
  padding: 16px 16px 16px 0;
}

.module-link.active .module-title,
.tree-link.active,
.leaf-link.active {
  color: var(--brand-strong);
}

.module-title {
  display: block;
  font-size: 15px;
  font-weight: 700;
}

.module-desc {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-soft);
}

.module-body {
  padding: 0 12px 14px;
  transform-origin: top;
}

.tree-node {
  margin-top: 4px;
}

.tree-bullet {
  width: 40px;
  height: 38px;
  flex-shrink: 0;
  position: relative;
}

.tree-bullet::after {
  content: "";
  position: absolute;
  top: 16px;
  left: 19px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #9cb29d;
}

.tree-link {
  flex: 1;
  padding: 10px 12px 10px 0;
  font-size: 14px;
  color: var(--text);
}

.tree-children {
  margin-left: 40px;
  padding: 6px 0 2px;
  display: grid;
  gap: 8px;
  transform-origin: top;
}

.leaf-link {
  width: 100%;
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--surface-soft);
  font-size: 13px;
  color: var(--text-soft);
}

.leaf-link.active,
.tree-link.active,
.module-link.active {
  background: transparent;
}

.leaf-link.active {
  color: var(--brand-strong);
  background: var(--brand-soft);
}

.article-panel {
  min-width: 0;
}

.article-wrap,
.empty-state {
  background: var(--surface);
  border: 1px solid rgba(40, 89, 58, 0.08);
  border-radius: 18px;
  box-shadow: 0 12px 32px rgba(32, 59, 41, 0.05);
}

.article-wrap {
  padding: 20px;
  will-change: opacity, transform;
}

.article-fade-enter-active,
.article-fade-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.article-fade-enter,
.article-fade-leave-to {
  opacity: 0;
  transform: translateY(8px);
}

.nav-collapse-enter-active,
.nav-collapse-leave-active {
  overflow: hidden;
  max-height: 720px;
  transition: opacity 0.2s ease, transform 0.2s ease, max-height 0.24s ease;
}

.nav-collapse-enter,
.nav-collapse-leave-to {
  opacity: 0;
  transform: translateY(-6px);
  max-height: 0;
}

.breadcrumb {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 18px;
}

.breadcrumb button {
  padding: 0;
  color: var(--text-soft);
  font-size: 12px;
}

.breadcrumb button:last-child {
  color: var(--brand-strong);
  font-weight: 600;
}

.hero-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 240px;
  gap: 18px;
  padding: 24px;
  border-radius: 18px;
  background:
    radial-gradient(circle at top right, rgba(55, 130, 79, 0.12), transparent 34%),
    linear-gradient(135deg, #fbfdf9 0%, #f0f6ee 100%);
  border: 1px solid var(--line);
}

.hero-kicker {
  font-size: 12px;
  color: var(--text-soft);
  letter-spacing: 0.1em;
  margin-bottom: 12px;
}

.hero-card h2 {
  margin: 0;
  font-size: 30px;
  line-height: 1.15;
  color: var(--brand-strong);
}

.hero-subtitle {
  margin: 10px 0 0;
  font-size: 18px;
  color: #40664a;
}

.hero-summary {
  margin: 14px 0 0;
  max-width: 60ch;
  color: var(--text-soft);
  line-height: 1.8;
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 18px;
}

.meta-chip {
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(40, 89, 58, 0.1);
  font-size: 12px;
  color: var(--brand-strong);
}

.meta-chip.ghost {
  color: var(--text-soft);
}

.hero-media-card {
  height: 100%;
  border-radius: 16px;
  padding: 18px;
  background: rgba(255,255,255,0.88);
  border: 1px solid rgba(40, 89, 58, 0.08);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.hero-media-title {
  font-size: 12px;
  color: var(--text-soft);
  margin-bottom: 6px;
}

.hero-media-card p {
  margin: 0;
  line-height: 1.7;
  color: var(--text);
}

.hero-media-card a {
  margin-top: 16px;
  color: var(--brand);
  font-size: 13px;
  text-decoration: none;
}

.article-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 20px;
  margin-top: 20px;
}

.content-column {
  min-width: 0;
}

.content-block {
  padding: 22px 0;
  border-bottom: 1px solid var(--surface-muted);
}

.content-block:last-child {
  border-bottom: 0;
}

.block-head {
  margin-bottom: 14px;
}

.block-head.compact {
  margin-bottom: 12px;
}

.block-kicker {
  display: inline-block;
  margin-bottom: 6px;
  font-size: 11px;
  color: var(--text-soft);
  letter-spacing: 0.1em;
}

.block-head h3 {
  margin: 0;
  font-size: 20px;
  color: var(--brand-strong);
}

.content-block p {
  margin: 0;
  line-height: 1.85;
  color: var(--text-soft);
}

.definition-text {
  font-size: 18px;
  color: var(--text);
}

.callout-box {
  border-radius: 16px;
  padding: 18px;
  border: 1px solid var(--line);
}

.tone-summary {
  background: #f6fbf5;
}

.tone-info {
  background: #f5f8fb;
}

.tone-success {
  background: #f2f9f3;
}

.bullet-list {
  margin: 0;
  padding-left: 20px;
  color: var(--text-soft);
  line-height: 1.85;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.metric-card,
.aside-metric {
  padding: 14px;
  border-radius: 14px;
  background: var(--surface-soft);
  border: 1px solid rgba(40, 89, 58, 0.08);
}

.metric-card-label,
.aside-metric span {
  display: block;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-soft);
  margin-bottom: 6px;
}

.metric-card strong,
.aside-metric strong {
  font-size: 15px;
  color: var(--brand-strong);
}

.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--line);
  border-radius: 16px;
}

table {
  width: 100%;
  border-collapse: collapse;
  min-width: 560px;
}

th,
td {
  padding: 12px 14px;
  border-bottom: 1px solid var(--surface-muted);
  font-size: 13px;
  text-align: left;
}

thead th {
  background: #f4f8f2;
  color: var(--brand-strong);
  font-weight: 600;
}

.table-empty {
  color: var(--text-soft);
  text-align: center;
  padding: 18px 14px;
}

.step-list {
  display: grid;
  gap: 12px;
}

.step-card {
  display: grid;
  grid-template-columns: 42px minmax(0, 1fr);
  gap: 12px;
  padding: 14px;
  border-radius: 16px;
  background: var(--surface-soft);
  border: 1px solid rgba(40, 89, 58, 0.08);
}

.step-index {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: var(--brand);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
}

.step-title-line {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
}

.step-title-line h4 {
  margin: 0;
  font-size: 15px;
  color: var(--brand-strong);
}

.step-meta {
  font-size: 12px;
  color: var(--text-soft);
}

.step-copy p {
  margin: 0;
  color: var(--text-soft);
}

.image-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.image-card {
  border: 1px solid var(--line);
  border-radius: 16px;
  overflow: hidden;
  background: var(--surface-soft);
}

.image-preview,
.image-fallback {
  display: block;
  width: 100%;
  height: 180px;
}

.image-fallback {
  background:
    linear-gradient(135deg, rgba(40, 89, 58, 0.16), rgba(40, 89, 58, 0.04)),
    repeating-linear-gradient(135deg, rgba(255,255,255,0.3), rgba(255,255,255,0.3) 12px, transparent 12px, transparent 24px);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--brand-strong);
  font-size: 14px;
}

.image-copy {
  padding: 14px;
}

.image-copy h4 {
  margin: 0 0 6px;
  font-size: 15px;
}

.image-copy p {
  margin: 0;
  font-size: 13px;
}

.image-copy a {
  display: inline-block;
  margin-top: 12px;
  font-size: 13px;
  color: var(--brand);
  text-decoration: none;
}

.source-list,
.tool-links,
.related-grid {
  display: grid;
  gap: 12px;
}

.source-card,
.related-card,
.tool-link,
.aside-source {
  display: block;
  padding: 14px;
  border-radius: 16px;
  border: 1px solid rgba(40, 89, 58, 0.08);
  background: var(--surface-soft);
  text-decoration: none;
  color: inherit;
}

.source-card strong,
.aside-source strong,
.related-card strong {
  display: block;
  margin-bottom: 6px;
  font-size: 14px;
  color: var(--brand-strong);
}

.source-card span,
.aside-source span,
.related-card p {
  font-size: 12px;
  line-height: 1.7;
  color: var(--text-soft);
}

.related-module {
  display: inline-block;
  margin-bottom: 8px;
  font-size: 11px;
  color: var(--text-soft);
  letter-spacing: 0.08em;
}

.tool-link {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.tool-link span {
  font-size: 14px;
  color: var(--brand-strong);
}

.tool-link svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.7;
}

.article-footer {
  margin-top: 24px;
  padding-top: 10px;
}

.footer-section + .footer-section {
  margin-top: 28px;
}

.footer-title,
.aside-title {
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--text-soft);
  margin-bottom: 12px;
}

.context-column {
  min-width: 0;
}

.context-stack {
  position: sticky;
  top: 18px;
  display: grid;
  gap: 14px;
}

.aside-card {
  padding: 16px;
  border-radius: 18px;
  background: linear-gradient(180deg, #ffffff 0%, #f5f8f4 100%);
  border: 1px solid rgba(40, 89, 58, 0.08);
}

.aside-link {
  display: block;
  width: 100%;
  padding: 10px 0;
  font-size: 13px;
  color: var(--text-soft);
  border-top: 1px solid var(--surface-muted);
}

.aside-link:first-of-type {
  border-top: 0;
  padding-top: 0;
}

.aside-link:last-of-type {
  padding-bottom: 0;
}

.aside-source + .aside-source {
  margin-top: 10px;
}

.empty-state {
  padding: 80px 32px;
  text-align: center;
}

.empty-badge {
  display: inline-flex;
  padding: 8px 14px;
  border-radius: 999px;
  background: var(--brand-soft);
  color: var(--brand-strong);
  font-size: 12px;
  margin-bottom: 16px;
}

.empty-state h2 {
  margin: 0 0 10px;
  font-size: 24px;
}

.empty-state p {
  margin: 0;
  color: var(--text-soft);
}

.mobile-overlay {
  display: none;
}

@media (max-width: 1240px) {
  .article-body {
    grid-template-columns: minmax(0, 1fr);
  }

  .context-column {
    display: none;
  }
}

@media (max-width: 960px) {
  .encyclopedia-page {
    padding: 12px;
  }

  .page-header {
    flex-direction: column;
    padding: 18px;
  }

  .mobile-nav-btn {
    display: inline-flex;
  }

  .header-metrics {
    min-width: 0;
    width: 100%;
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .page-shell {
    grid-template-columns: minmax(0, 1fr);
  }

  .nav-panel {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: min(86vw, 360px);
    height: auto;
    z-index: 1200;
    transform: translateX(-100%);
    transition: transform 0.24s ease;
    border-radius: 0 18px 18px 0;
  }

  .nav-panel.open {
    transform: translateX(0);
  }

  .nav-close,
  .mobile-overlay {
    display: block;
  }

  .mobile-overlay {
    position: fixed;
    inset: 0;
    background: rgba(14, 24, 15, 0.45);
    z-index: 1100;
  }

  .hero-card {
    grid-template-columns: minmax(0, 1fr);
    padding: 18px;
  }

  .hero-card h2 {
    font-size: 26px;
  }

  .metric-grid,
  .image-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

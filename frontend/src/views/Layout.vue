<template>
  <el-container class="layout">
    <el-aside v-if="!isMobile" width="180px" class="aside">
      <div class="logo"><el-icon class="logo-icon"><Calendar /></el-icon><span>智能日程</span></div>
      <el-menu :default-active="activeMenu" router class="menu" @select="drawerVisible = false">
        <el-menu-item-group v-for="group in menuGroups" :key="group.title" :title="group.title">
          <el-menu-item v-for="item in group.items" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </el-menu-item>
        </el-menu-item-group>
      </el-menu>
    </el-aside>

    <el-drawer
      v-if="isMobile"
      v-model="drawerVisible"
      direction="ltr"
      size="220px"
      :with-header="false"
      class="mobile-drawer"
    >
      <div class="logo"><el-icon class="logo-icon"><Calendar /></el-icon><span>智能日程</span></div>
      <el-menu :default-active="activeMenu" router class="menu" @select="drawerVisible = false">
        <el-menu-item-group v-for="group in menuGroups" :key="group.title" :title="group.title">
          <el-menu-item v-for="item in group.items" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </el-menu-item>
        </el-menu-item-group>
      </el-menu>
    </el-drawer>

    <el-container>
      <el-header class="header">
        <div class="header-left">
          <el-button v-if="isMobile" link :icon="Menu" class="menu-btn" @click="drawerVisible = true" />
          <span class="page-title">{{ route.meta.title || '' }}</span>
        </div>
        <el-dropdown @command="handleCommand">
          <span class="user">
            {{ userStore.displayName }}
            <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile">账号：{{ userStore.user?.username }}</el-dropdown-item>
              <el-dropdown-item command="settings" divided>系统设置</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>

      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowDown,
  Calendar,
  ChatDotRound,
  CircleCheck,
  CollectionTag,
  DataLine,
  List,
  Menu,
  PieChart,
  Setting
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)
const isMobile = ref(window.innerWidth < 768)
const drawerVisible = ref(false)

const menuGroups = [
  {
    title: '日程',
    items: [
      { path: '/', label: '概览', icon: DataLine },
      { path: '/calendar', label: '日历视图', icon: Calendar },
      { path: '/tasks', label: '任务列表', icon: List },
      { path: '/completed', label: '已完成', icon: CircleCheck }
    ]
  },
  {
    title: '管理',
    items: [
      { path: '/categories', label: '分类管理', icon: CollectionTag },
      { path: '/statistics', label: '数据统计', icon: PieChart }
    ]
  },
  {
    title: '智能与系统',
    items: [
      { path: '/assistant', label: '智能助手', icon: ChatDotRound },
      { path: '/settings', label: '设置', icon: Setting }
    ]
  }
]

function onResize() {
  isMobile.value = window.innerWidth < 768
  if (!isMobile.value) drawerVisible.value = false
}

function handleCommand(command) {
  if (command === 'settings') router.push('/settings')
  if (command === 'logout') {
    userStore.logout()
    ElMessage.success('已退出登录')
    router.push('/login')
  }
}

onMounted(() => {
  window.addEventListener('resize', onResize)
  // 刷新页面后补齐用户信息，令牌失效时由拦截器引导重新登录
  userStore.loadProfile().catch(() => {})
})

onUnmounted(() => {
  window.removeEventListener('resize', onResize)
})
</script>

<style scoped>
.layout {
  height: 100%;
}

.aside {
  background: #fff;
  border-right: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
}

.logo {
  height: 56px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 18px;
  font-size: 16px;
  font-weight: 600;
  color: #409eff;
  border-bottom: 1px solid #f2f6fc;
}

.logo-icon {
  font-size: 19px;
}

.menu {
  border-right: none;
  flex: 1;
  padding-top: 6px;
}

.menu :deep(.el-menu-item-group__title) {
  padding: 8px 20px 2px;
  font-size: 11px;
  color: #a8abb2;
}

.menu :deep(.el-menu-item) {
  height: 40px;
  line-height: 40px;
  margin: 2px 10px;
  border-radius: 6px;
}

.menu :deep(.el-menu-item.is-active) {
  position: relative;
  background: #ecf5ff;
  font-weight: 600;
}

.menu :deep(.el-menu-item.is-active)::before {
  content: '';
  position: absolute;
  left: 0;
  top: 10px;
  bottom: 10px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--app-primary);
}

.mobile-drawer :deep(.el-drawer__body) {
  padding: 0;
  display: flex;
  flex-direction: column;
}

.header {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 6px;
}

.menu-btn {
  font-size: 18px;
  padding: 6px;
}

.page-title {
  font-size: 15px;
  font-weight: 500;
}

.user {
  display: flex;
  align-items: center;
  gap: 4px;
  cursor: pointer;
  font-size: 14px;
  color: #606266;
}

.main {
  padding: 16px;
  overflow-y: auto;
}

@media (max-width: 767px) {
  .main {
    padding: 10px;
  }
}
</style>

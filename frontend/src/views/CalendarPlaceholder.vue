<template>
  <el-card shadow="never" class="placeholder">
    <el-empty description="日历视图将在 Day 2 接入">
      <el-space direction="vertical" alignment="center">
        <p>日视图 / 周视图 / 月视图将使用 FullCalendar 渲染，数据直接取 <code>GET /api/tasks</code>。</p>
        <p>当前后端接口已就绪，可直接在 Swagger（127.0.0.1:8000/docs）中调试。</p>
      </el-space>
    </el-empty>
  </el-card>
</template>

<style scoped>
.placeholder {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

p {
  margin: 4px 0;
  color: #909399;
  font-size: 13px;
}
</style>

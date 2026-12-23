"""后端冒烟测试：不依赖第三方库，直接跑通核心链路。

用法（先启动后端）：
    python tests/smoke_test.py
"""

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta

BASE = "http://127.0.0.1:8000/api"
TOKEN = ""


def call(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    url = BASE + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Content-Type", "application/json")
    if TOKEN:
        request.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def check(name: str, ok: bool, detail: str = "") -> bool:
    print(f"{'[PASS]' if ok else '[FAIL]'} {name} {detail}")
    return ok


def main() -> int:
    global TOKEN
    passed = 0
    total = 0

    total += 1
    status, body = call("GET", "/health")
    passed += check("健康检查", status == 200 and body["data"]["db"], f"-> {body['message']}")

    total += 1
    status, body = call("POST", "/auth/login", {"username": "demo", "password": "123456"})
    ok = status == 200 and body["code"] == 0
    passed += check("登录 demo 账号", ok)
    if not ok:
        print("登录失败，后续用例终止")
        return 1
    TOKEN = body["data"]["access_token"]

    total += 1
    status, body = call("POST", "/auth/login", {"username": "demo", "password": "wrong"})
    passed += check("错误密码被拒绝", status == 401, f"-> {body['message']}")

    total += 1
    status, body = call("GET", "/auth/me")
    passed += check("获取当前用户", status == 200 and body["data"]["username"] == "demo")

    total += 1
    status, body = call("GET", "/categories")
    cats = body.get("data") or []
    passed += check("分类列表", status == 200 and len(cats) == 5, f"-> {len(cats)} 个分类")

    total += 1
    status, body = call("GET", "/tasks")
    passed += check("任务列表", status == 200 and body["data"]["total"] >= 10,
                    f"-> {body['data']['total']} 条")

    total += 1
    start = (datetime.now()).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    end = (datetime.now() + timedelta(days=1)).replace(hour=0, minute=0, second=0,
                                                       microsecond=0).isoformat()
    status, body = call("GET", f"/tasks?start={start}&end={end}")
    passed += check("按日期区间筛选", status == 200, f"-> 今日 {body['data']['total']} 条")

    total += 1
    work_id = next((c["id"] for c in cats if c["name"] == "工作"), None)
    payload = {
        "title": "冒烟测试任务",
        "description": "由 smoke_test.py 自动创建",
        "start_time": (datetime.now() + timedelta(days=2)).replace(hour=9, minute=0).isoformat(),
        "end_time": (datetime.now() + timedelta(days=2)).replace(hour=10, minute=0).isoformat(),
        "category_id": work_id,
        "priority": "高",
        "status": "待办",
        "remark": "可删除",
    }
    status, body = call("POST", "/tasks", payload)
    task_id = (body.get("data") or {}).get("id")
    passed += check("新建任务", status == 201 and task_id is not None, f"-> id={task_id}")

    total += 1
    status, body = call("GET", f"/tasks/{task_id}")
    passed += check("查询任务详情", status == 200 and body["data"]["title"] == "冒烟测试任务")

    total += 1
    status, body = call("PATCH", f"/tasks/{task_id}/status", {"status": "已完成"})
    passed += check("标记完成", status == 200 and body["data"]["status"] == "已完成")

    total += 1
    status, body = call("PUT", f"/tasks/{task_id}", {"priority": "低", "remark": "改过"})
    passed += check("编辑任务", status == 200 and body["data"]["priority"] == "低")

    total += 1
    status, body = call("PUT", f"/tasks/{task_id}",
                        {"start_time": (datetime.now() + timedelta(days=3)).isoformat(),
                         "end_time": (datetime.now() + timedelta(days=2)).isoformat()})
    passed += check("结束早于开始被拦截", status == 400, f"-> {body['message']}")

    total += 1
    status, body = call("POST", "/tasks", {"title": "", "start_time": "2026-01-01T09:00:00",
                                           "end_time": "2026-01-01T10:00:00"})
    passed += check("空标题被拦截", status == 422, f"-> {body['message'][:40]}")

    total += 1
    status, body = call("DELETE", f"/tasks/{task_id}")
    passed += check("删除任务", status == 200)

    total += 1
    saved, TOKEN = TOKEN, ""          # 清空令牌，验证鉴权拦截
    status, body = call("GET", "/tasks")
    TOKEN = saved
    passed += check("未登录访问被拒绝", status in (401, 403), f"-> {body['message']}")

    print(f"\n通过 {passed}/{total}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())

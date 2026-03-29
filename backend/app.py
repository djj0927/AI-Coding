from datetime import datetime

from flask import Flask, request, jsonify
from flask_cors import CORS

try:
    from db import (
        add_application,
        add_club,
        get_club_by_id,
        get_clubs,
        get_user,
        get_user_from_token,
        get_applications,
        get_applications_by_user,
        init_db,
        update_application_status,
    )
except ImportError:
    from backend.db import (
        add_application,
        add_club,
        get_club_by_id,
        get_clubs,
        get_user,
        get_user_from_token,
        get_applications,
        get_applications_by_user,
        init_db,
        update_application_status,
    )

app = Flask(__name__, static_folder="../frontend", static_url_path="")
CORS(app)

questions = [
    {
        "id": 1,
        "text": "你更喜欢哪类活动？",
        "options": [
            {"label": "拍照与创意表达", "tag": "摄影"},
            {"label": "编程与技术开发", "tag": "编程"},
            {"label": "公益与志愿服务", "tag": "公益"},
        ],
    },
    {
        "id": 2,
        "text": "你更看重什么样的社团体验？",
        "options": [
            {"label": "团队创作与展览", "tag": "创意"},
            {"label": "项目实战与创新", "tag": "创新"},
            {"label": "帮助他人和社会影响", "tag": "组织"},
        ],
    },
    {
        "id": 3,
        "text": "你希望在社团中获得哪种成长？",
        "options": [
            {"label": "技能提升与工具掌握", "tag": "技术"},
            {"label": "逻辑思维与问题解决", "tag": "算法"},
            {"label": "沟通协调与团队合作", "tag": "沟通"},
        ],
    },
]


def score_club(club, selected_tags):
    score = 0
    for tag in club.get("tags", []):
        if tag in selected_tags:
            score += 10
    score += int(club.get("hotness", 0) / 10)
    return score


def auth_required(request, role=None):
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth.split(" ", 1)[1]
    user = get_user_from_token(token)
    if not user:
        return None
    if role and user.get("role") != role:
        return None
    return user


@app.route("/api/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True) or {}
    username = payload.get("username")
    password = payload.get("password")
    if not username or not password:
        return jsonify({"error": "用户名或密码不能为空"}), 400

    user = get_user(username, password)
    if not user:
        return jsonify({"error": "账号或密码错误"}), 401

    token = f"{user['username']}-token"
    return jsonify({"token": token, "role": user["role"]})


@app.route("/api/me", methods=["GET"])
def me():
    user = auth_required(request)
    if not user:
        return jsonify({"error": "授权失败"}), 401
    return jsonify({"username": user["username"], "role": user["role"]})


@app.route("/api/clubs", methods=["GET"])
def api_get_clubs():
    return jsonify(get_clubs())


@app.route("/api/admin/clubs", methods=["POST"])
def api_add_club():
    if not auth_required(request, role="admin"):
        return jsonify({"error": "管理员权限不足"}), 403

    payload = request.get_json(silent=True) or {}
    name = payload.get("name")
    category = payload.get("category")
    tags = payload.get("tags", [])
    description = payload.get("description")
    recruitment_period = payload.get("recruitment_period")
    quota = payload.get("quota")
    contact = payload.get("contact")
    hotness = payload.get("hotness", 80)

    if not (name and category and tags and description and recruitment_period and quota and contact):
        return jsonify({"error": "社团信息不完整"}), 400

    add_club({
        "name": name,
        "category": category,
        "tags": tags,
        "description": description,
        "recruitment_period": recruitment_period,
        "quota": quota,
        "contact": contact,
        "hotness": hotness,
    })
    return jsonify({"message": "社团保存成功", "success": True})


@app.route("/api/questions", methods=["GET"])
def api_get_questions():
    return jsonify(questions)


@app.route("/api/recommend", methods=["POST"])
def recommend():
    payload = request.get_json(silent=True) or {}
    selected_tags = payload.get("tags", [])
    if not selected_tags:
        return jsonify({"error": "缺少兴趣标签"}), 400

    clubs = get_clubs()
    sorted_clubs = sorted(clubs, key=lambda club: score_club(club, selected_tags), reverse=True)
    return jsonify({"recommendations": sorted_clubs})


@app.route("/api/apply", methods=["POST"])
def api_apply_club():
    payload = request.get_json(silent=True) or {}
    name = payload.get("name")
    student_id = payload.get("student_id")
    club_id = payload.get("club_id")
    reason = payload.get("reason", "")

    if not (name and student_id and club_id):
        return jsonify({"error": "报名信息不完整"}), 400

    club = get_club_by_id(club_id)
    if club is None:
        return jsonify({"error": "未找到对应社团"}), 404

    user = auth_required(request)
    application_id = add_application({
        "name": name,
        "student_id": student_id,
        "username": user.get("username") if user else None,
        "club_id": club_id,
        "club_name": club["name"],
        "reason": reason,
        "created_at": datetime.now().isoformat(),
    })

    return jsonify({
        "message": "报名提交成功",
        "application": {
            "id": application_id,
            "name": name,
            "student_id": student_id,
            "club_id": club_id,
            "club_name": club["name"],
            "reason": reason,
            "status": "待审核",
        },
    })


@app.route("/api/applications", methods=["GET"])
def api_get_applications():
    user = auth_required(request)
    if not user:
        return jsonify({"error": "管理员或学生用户才能查看报名数据"}), 401

    if user.get("role") == "admin":
        return jsonify(get_applications())
    return jsonify(get_applications_by_user(user.get("username")))


@app.route("/api/admin/applications/<int:application_id>/status", methods=["POST"])
def update_application_status_route(application_id):
    if not auth_required(request, role="admin"):
        return jsonify({"error": "管理员权限不足"}), 403

    payload = request.get_json(silent=True) or {}
    status = payload.get("status")
    if status is None:
        return jsonify({"error": "无效状态"}), 400
    status = str(status).strip()
    if status == "通过":
        status = "已通过"
    elif status == "拒绝":
        status = "已拒绝"
    if not status:
        return jsonify({"error": "无效状态"}), 400

    update_application_status(application_id, status)
    return jsonify({"message": "报名状态已更新"})


@app.route("/")
def root():
    return app.send_static_file("index.html")


@app.route("/admin")
def admin_page():
    return app.send_static_file("admin.html")


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)

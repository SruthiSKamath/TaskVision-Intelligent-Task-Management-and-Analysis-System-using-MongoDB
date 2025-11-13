from flask import Flask, render_template, request, jsonify
from pymongo import MongoClient, ASCENDING, DESCENDING, TEXT
from bson.objectid import ObjectId
import os
from datetime import datetime, timezone
import pymongo

app = Flask(__name__, static_folder="static", template_folder="templates")

# ---------- CONFIG ----------
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
DB_NAME = os.environ.get("DB_NAME", "taskvision")
PORT = int(os.environ.get("PORT", 5001))
# ----------------------------

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

tasks_col = db.tasks
users_col = db.users
projects_col = db.projects

def ensure_indexes():
    tasks_col.create_index([("title", TEXT), ("description", TEXT)], name="task_text_idx")
    tasks_col.create_index([("status", ASCENDING)], name="task_status_idx")
    tasks_col.create_index([("due_date", ASCENDING)], name="task_due_idx")
    tasks_col.create_index([("tags", ASCENDING)], name="task_tags_idx")
    tasks_col.create_index([("assignee_id", ASCENDING)], name="task_assignee_idx")
    users_col.create_index([("email", ASCENDING)], unique=True, sparse=True)
    projects_col.create_index([("name", TEXT)], name="project_text_idx")

ensure_indexes()

def now_utc():
    return datetime.now(timezone.utc)

def to_objid(id_str):
    try:
        return ObjectId(id_str)
    except Exception:
        return None

def fix_id(doc):
    if not doc:
        return doc
    doc["_id"] = str(doc["_id"])
    if doc.get("due_date") and isinstance(doc["due_date"], datetime):
        doc["due_date"] = doc["due_date"].isoformat()
    return doc

@app.route("/")
def index():
    return render_template("index.html")

# ------------- TASK APIs ----------------
@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    cursor = tasks_col.find().sort("created_at", DESCENDING)
    docs = [fix_id(d) for d in cursor]
    return jsonify(docs)

@app.route("/api/tasks", methods=["POST"])
def add_task():
    data = request.json or {}
    title = data.get("title", "").strip()
    if not title:
        return jsonify({"error": "Title required"}), 400

    due_date = None
    if data.get("due_date"):
        try:
            due_date = datetime.fromisoformat(data["due_date"].replace("Z", "+00:00"))
        except Exception:
            return jsonify({"error": "Invalid due_date format"}), 400

    task = {
        "title": title,
        "description": data.get("description", "").strip(),
        "priority": data.get("priority", "Medium"),
        "status": "Pending",
        "created_at": now_utc(),
        "updated_at": now_utc(),
        "due_date": due_date,
    }

    res = tasks_col.insert_one(task)
    task["_id"] = str(res.inserted_id)
    if task["due_date"]:
        task["due_date"] = task["due_date"].isoformat()
    return jsonify(task), 201

@app.route("/api/tasks/<task_id>/toggle", methods=["POST"])
def toggle_task_status(task_id):
    oid = to_objid(task_id)
    if not oid:
        return jsonify({"error": "Invalid id"}), 400
    task = tasks_col.find_one({"_id": oid})
    if not task:
        return jsonify({"error": "Not found"}), 404
    new_status = "Done" if task["status"] != "Done" else "Pending"
    tasks_col.update_one({"_id": oid}, {"$set": {"status": new_status, "updated_at": now_utc()}})
    return jsonify({"_id": str(oid), "status": new_status})

@app.route("/api/tasks/<task_id>", methods=["DELETE"])
def delete_task(task_id):
    oid = to_objid(task_id)
    if not oid:
        return jsonify({"error": "Invalid id"}), 400
    res = tasks_col.delete_one({"_id": oid})
    if res.deleted_count == 0:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"deleted": True})

# ------------- ANALYTICS ----------------
@app.route("/api/analytics/status_counts", methods=["GET"])
def status_counts():
    pipeline = [{"$group": {"_id": "$status", "count": {"$sum": 1}}}]
    results = list(tasks_col.aggregate(pipeline))
    out = {r["_id"]: r["count"] for r in results}
    return jsonify(out)

@app.route("/api/analytics/overdue", methods=["GET"])
def overdue_tasks():
    now = now_utc()
    docs = list(tasks_col.find({"due_date": {"$lt": now}, "status": {"$ne": "Done"}}))
    for d in docs:
        fix_id(d)
    return jsonify(docs)

if __name__ == "__main__":
    app.run(debug=True, port=PORT)

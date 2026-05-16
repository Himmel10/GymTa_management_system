from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from datetime import datetime, date, timedelta
from functools import wraps
import json
import os
import uuid
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")

# File upload configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE


# ─────────────────────────────────────────────
#  AUTH DECORATOR
# ─────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


# ─────────────────────────────────────────────
#  OOP CLASSES
# ─────────────────────────────────────────────

class Membership:
    PLANS = {
        "basic":    {"name": "Basic",      "price": 999,   "duration_days": 30,  "sessions": 0, "description": "Gym access only"},
        "standard": {"name": "Standard",   "price": 1799,  "duration_days": 30,  "sessions": 4, "description": "Gym access + 4 trainer sessions"},
        "premium":  {"name": "Premium",    "price": 2999,  "duration_days": 30,  "sessions": 8, "description": "Gym access + 8 trainer sessions"},
        "annual":   {"name": "Annual",     "price": 9999,  "duration_days": 365, "sessions": 0, "description": "Unlimited gym access for a full year"},
    }

    def __init__(self, membership_id, member_id, plan_key, start_date=None):
        self.membership_id = membership_id
        self.member_id = member_id
        self.plan_key = plan_key
        plan = self.PLANS.get(plan_key, self.PLANS["basic"])
        self.plan_name = plan["name"]
        self.price = plan["price"]
        self.duration_days = plan["duration_days"]
        self.sessions_included = plan["sessions"]
        self.start_date = start_date or date.today().isoformat()
        self.end_date = (
            date.fromisoformat(self.start_date) + timedelta(days=self.duration_days)
        ).isoformat()
        self.status = "active"

    def is_active(self):
        return date.today() <= date.fromisoformat(self.end_date)

    def days_remaining(self):
        delta = date.fromisoformat(self.end_date) - date.today()
        return max(delta.days, 0)

    def to_dict(self):
        return {
            "membership_id": self.membership_id,
            "member_id": self.member_id,
            "plan_key": self.plan_key,
            "plan_name": self.plan_name,
            "price": self.price,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "sessions_included": self.sessions_included,
            "status": "active" if self.is_active() else "expired",
            "days_remaining": self.days_remaining(),
        }


class Member:
    def __init__(self, member_id, first_name, last_name, email, phone,
                 age=None, address=None, photo_url=None, emergency_contact=None, created_at=None):
        self.member_id = member_id
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.phone = phone
        self.age = age or ""
        self.address = address or ""
        self.photo_url = photo_url or ""
        self.emergency_contact = emergency_contact or ""
        self.created_at = created_at or datetime.now().isoformat()

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def to_dict(self):
        return {
            "member_id": self.member_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "age": self.age,
            "address": self.address,
            "photo_url": self.photo_url,
            "emergency_contact": self.emergency_contact,
            "created_at": self.created_at,
        }


class Trainer:
    SPECIALIZATIONS = [
        "Strength Training", "Cardio & Endurance", "HIIT",
        "Yoga & Flexibility", "Crossfit", "Bodybuilding",
        "Sports Performance", "Rehabilitation",
    ]

    def __init__(self, trainer_id, first_name, last_name, email, phone,
                 specialization, rate_per_hour, photo_url=None, bio=None, created_at=None):
        self.trainer_id = trainer_id
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.phone = phone
        self.specialization = specialization
        self.rate_per_hour = rate_per_hour
        self.photo_url = photo_url or ""
        self.bio = bio or ""
        self.created_at = created_at or datetime.now().isoformat()

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def to_dict(self):
        return {
            "trainer_id": self.trainer_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "specialization": self.specialization,
            "rate_per_hour": self.rate_per_hour,
            "photo_url": self.photo_url,
            "bio": self.bio,
            "created_at": self.created_at,
        }


class Attendance:
    def __init__(self, attendance_id, member_id, check_in_time=None,
                 check_out_time=None, notes=None):
        self.attendance_id = attendance_id
        self.member_id = member_id
        self.check_in_time = check_in_time or datetime.now().isoformat()
        self.check_out_time = check_out_time
        self.notes = notes or ""

    def check_out(self):
        if not self.check_out_time:
            self.check_out_time = datetime.now().isoformat()

    def duration_minutes(self):
        if not self.check_out_time:
            return None
        t1 = datetime.fromisoformat(self.check_in_time)
        t2 = datetime.fromisoformat(self.check_out_time)
        return int((t2 - t1).total_seconds() / 60)

    def to_dict(self):
        return {
            "attendance_id": self.attendance_id,
            "member_id": self.member_id,
            "check_in_time": self.check_in_time,
            "check_out_time": self.check_out_time,
            "duration_minutes": self.duration_minutes(),
            "notes": self.notes,
        }


class Session:
    STATUS_CHOICES = ["scheduled", "completed", "cancelled"]

    def __init__(self, session_id, member_id, trainer_id, session_date,
                 session_time, duration_minutes=60, focus=None,
                 status="scheduled", notes=None, created_at=None):
        self.session_id = session_id
        self.member_id = member_id
        self.trainer_id = trainer_id
        self.session_date = session_date
        self.session_time = session_time
        self.duration_minutes = duration_minutes
        self.focus = focus or ""
        self.status = status
        self.notes = notes or ""
        self.created_at = created_at or datetime.now().isoformat()

    def to_dict(self):
        return {
            "session_id": self.session_id,
            "member_id": self.member_id,
            "trainer_id": self.trainer_id,
            "session_date": self.session_date,
            "session_time": self.session_time,
            "duration_minutes": self.duration_minutes,
            "focus": self.focus,
            "status": self.status,
            "notes": self.notes,
            "created_at": self.created_at,
        }


# ─────────────────────────────────────────────
#  IN-MEMORY DATA STORE  (dict-of-dicts)
# ─────────────────────────────────────────────

DB = {
    "members":     {},
    "trainers":    {},
    "memberships": {},
    "attendance":  {},
    "sessions":    {},
    "plans":       {},
    "session_prices": {},
}

# Data persistence paths
DB_DIR = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(DB_DIR, exist_ok=True)

DB_PATHS = {
    "members": os.path.join(DB_DIR, 'members.json'),
    "trainers": os.path.join(DB_DIR, 'trainers.json'),
    "memberships": os.path.join(DB_DIR, 'memberships.json'),
    "attendance": os.path.join(DB_DIR, 'attendance.json'),
    "sessions": os.path.join(DB_DIR, 'sessions.json'),
    "plans": os.path.join(DB_DIR, 'plans.json'),
    "session_prices": os.path.join(DB_DIR, 'session_prices.json'),
}


def load_db():
    """Load all data from JSON files"""
    global DB
    for key, path in DB_PATHS.items():
        if os.path.exists(path):
            try:
                with open(path, 'r') as f:
                    DB[key] = json.load(f)
                    # Validate session_prices structure
                    if key == "session_prices":
                        required_sessions = {"morning", "afternoon", "night"}
                        if not all(s in DB[key] for s in required_sessions):
                            print("Warning: session_prices.json has invalid structure, reinitializing...")
                            DB[key] = {
                                "morning": {"price": 40, "hours": "8 AM - 12 PM"},
                                "afternoon": {"price": 60, "hours": "1 PM - 6 PM"},
                                "night": {"price": 60, "hours": "7 PM - 10 PM"},
                            }
            except Exception as e:
                print(f"Error loading {key}: {e}")
                DB[key] = {}
        else:
            # Initialize plans from Membership.PLANS if file doesn't exist
            if key == "plans":
                DB[key] = Membership.PLANS.copy()
            # Initialize default session prices if file doesn't exist
            elif key == "session_prices":
                DB[key] = {
                    "morning": {"price": 40, "hours": "8 AM - 12 PM"},
                    "afternoon": {"price": 60, "hours": "1 PM - 6 PM"},
                    "night": {"price": 60, "hours": "7 PM - 10 PM"},
                }
            else:
                DB[key] = {}


def save_db():
    """Save all data to JSON files"""
    for key, path in DB_PATHS.items():
        try:
            with open(path, 'w') as f:
                json.dump(DB[key], f, indent=2)
        except Exception as e:
            print(f"Error saving {key}: {e}")


def save_collection(collection_name):
    """Save a single collection to JSON file"""
    if collection_name in DB_PATHS:
        try:
            path = DB_PATHS[collection_name]
            with open(path, 'w') as f:
                json.dump(DB[collection_name], f, indent=2)
        except Exception as e:
            print(f"Error saving {collection_name}: {e}")





# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_uploaded_file(file):
    if not file or file.filename == '':
        return None
    if not allowed_file(file.filename):
        return None
    filename = secure_filename(f"{uuid.uuid4().hex}_{file.filename}")
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    return f"/static/uploads/{filename}"

def new_id(prefix, store):
    return f"{prefix}-{str(uuid.uuid4())[:8].upper()}"


def stats():
    total_members = len(DB["members"])
    active_memberships = sum(
        1 for m in DB["memberships"].values() if m["status"] == "active"
    )
    today_str = date.today().isoformat()
    today_checkins = sum(
        1 for a in DB["attendance"].values()
        if a["check_in_time"][:10] == today_str
    )
    upcoming_sessions = sum(
        1 for s in DB["sessions"].values()
        if s["session_date"] >= today_str and s["status"] == "scheduled"
    )
    revenue = sum(m["price"] for m in DB["memberships"].values())
    return {
        "total_members": total_members,
        "active_memberships": active_memberships,
        "today_checkins": today_checkins,
        "upcoming_sessions": upcoming_sessions,
        "revenue": revenue,
    }


# ─────────────────────────────────────────────
#  ROUTES – PAGES
# ─────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        # Simple authentication (customize as needed)
        if username and password:
            session["user"] = username
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html", stats=stats())


@app.route("/members")
@login_required
def members_page():
    return render_template("members.html")


@app.route("/trainers")
@login_required
def trainers_page():
    return render_template("trainers.html")


@app.route("/attendance")
@login_required
def attendance_page():
    return render_template("attendance.html")


@app.route("/sessions")
@login_required
def sessions_page():
    return render_template("sessions.html")


@app.route("/memberships")
@login_required
def memberships_page():
    return render_template("memberships.html")


@app.route("/reports")
@login_required
def reports_page():
    return render_template("reports.html")


# ─────────────────────────────────────────────
#  API – FILE UPLOAD
# ─────────────────────────────────────────────

@app.route("/api/upload", methods=["POST"])
@login_required
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if not allowed_file(file.filename):
        return jsonify({"error": "File type not allowed"}), 400
    
    try:
        file_url = save_uploaded_file(file)
        if not file_url:
            return jsonify({"error": "Failed to save file"}), 400
        return jsonify({"file_url": file_url}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─────────────────────────────────────────────
#  API – MEMBERS
# ─────────────────────────────────────────────

@app.route("/api/members", methods=["GET"])
def get_members():
    members = list(DB["members"].values())
    # Attach active membership info
    for m in members:
        mid = m["member_id"]
        active = next(
            (ms for ms in DB["memberships"].values()
             if ms["member_id"] == mid and ms["status"] == "active"),
            None
        )
        m["active_membership"] = active
    return jsonify(members)


@app.route("/api/members", methods=["POST"])
def create_member():
    # Handle file upload
    photo_url = ""
    if 'photo' in request.files:
        file = request.files['photo']
        if file and file.filename != '' and allowed_file(file.filename):
            photo_url = save_uploaded_file(file)
    
    # Get form data
    first_name = request.form.get("first_name", "")
    last_name = request.form.get("last_name", "")
    email = request.form.get("email", "")
    phone = request.form.get("phone", "")
    age = request.form.get("age", "")
    address = request.form.get("address", "")
    emergency_contact = request.form.get("emergency_contact", "")
    plan_key = request.form.get("plan_key", "basic")
    
    member_id = new_id("MBR", DB["members"])
    member = Member(
        member_id,
        first_name, last_name,
        email, phone,
        age=age,
        address=address,
        photo_url=photo_url,
        emergency_contact=emergency_contact,
    )
    DB["members"][member_id] = member.to_dict()
    save_collection("members")

    # Auto-create membership if plan provided
    membership_info = None
    if plan_key:
        ms_id = new_id("MS", DB["memberships"])
        ms = Membership(ms_id, member_id, plan_key)
        DB["memberships"][ms_id] = ms.to_dict()
        membership_info = ms.to_dict()
        save_collection("memberships")

    return jsonify({"member": member.to_dict(), "membership": membership_info}), 201


@app.route("/api/members/<member_id>", methods=["GET"])
def get_member(member_id):
    m = DB["members"].get(member_id)
    if not m:
        return jsonify({"error": "Not found"}), 404
    # Attach memberships
    m["memberships"] = [ms for ms in DB["memberships"].values()
                        if ms["member_id"] == member_id]
    # Attach attendance history
    m["attendance"] = sorted(
        [a for a in DB["attendance"].values() if a["member_id"] == member_id],
        key=lambda x: x["check_in_time"], reverse=True
    )
    return jsonify(m)


@app.route("/api/members/<member_id>", methods=["PUT"])
def update_member(member_id):
    if member_id not in DB["members"]:
        return jsonify({"error": "Not found"}), 404
    
    # Handle file upload if present
    if 'photo' in request.files:
        file = request.files['photo']
        if file and file.filename != '' and allowed_file(file.filename):
            photo_url = save_uploaded_file(file)
            DB["members"][member_id]["photo_url"] = photo_url
    
    # Update other fields from form data
    fields_to_update = ['first_name', 'last_name', 'email', 'phone', 'age', 'address', 'emergency_contact']
    for field in fields_to_update:
        if field in request.form:
            DB["members"][member_id][field] = request.form.get(field, "")
    
    save_collection("members")
    return jsonify(DB["members"][member_id])


@app.route("/api/members/<member_id>", methods=["DELETE"])
def delete_member(member_id):
    if member_id not in DB["members"]:
        return jsonify({"error": "Not found"}), 404
    del DB["members"][member_id]
    save_collection("members")
    return jsonify({"deleted": member_id})


# ─────────────────────────────────────────────
#  API – TRAINERS
# ─────────────────────────────────────────────

@app.route("/api/trainers", methods=["GET"])
def get_trainers():
    return jsonify(list(DB["trainers"].values()))


@app.route("/api/trainers/<trainer_id>", methods=["GET"])
def get_trainer(trainer_id):
    if trainer_id not in DB["trainers"]:
        return jsonify({"error": "Not found"}), 404
    return jsonify(DB["trainers"][trainer_id])


@app.route("/api/trainers", methods=["POST"])
def create_trainer():
    # Handle file upload
    photo_url = ""
    if 'photo' in request.files:
        file = request.files['photo']
        if file and file.filename != '' and allowed_file(file.filename):
            photo_url = save_uploaded_file(file)
    
    # Get form data
    first_name = request.form.get("first_name", "")
    last_name = request.form.get("last_name", "")
    email = request.form.get("email", "")
    phone = request.form.get("phone", "")
    specialization = request.form.get("specialization", "")
    rate_per_hour = float(request.form.get("rate_per_hour", 500))
    bio = request.form.get("bio", "")
    
    trainer_id = new_id("TRN", DB["trainers"])
    trainer = Trainer(
        trainer_id,
        first_name, last_name,
        email, phone,
        specialization,
        rate_per_hour,
        photo_url=photo_url,
        bio=bio,
    )
    DB["trainers"][trainer_id] = trainer.to_dict()
    save_collection("trainers")
    return jsonify(trainer.to_dict()), 201


@app.route("/api/trainers/<trainer_id>", methods=["PUT"])
def update_trainer(trainer_id):
    if trainer_id not in DB["trainers"]:
        return jsonify({"error": "Not found"}), 404
    
    # Handle file upload if present
    if 'photo' in request.files:
        file = request.files['photo']
        if file and file.filename != '' and allowed_file(file.filename):
            photo_url = save_uploaded_file(file)
            DB["trainers"][trainer_id]["photo_url"] = photo_url
    
    # Update other fields from form data
    fields_to_update = ['first_name', 'last_name', 'email', 'phone', 'specialization', 'rate_per_hour', 'bio']
    for field in fields_to_update:
        if field in request.form:
            DB["trainers"][trainer_id][field] = request.form.get(field, "")
    
    save_collection("trainers")
    return jsonify(DB["trainers"][trainer_id])


@app.route("/api/trainers/<trainer_id>", methods=["DELETE"])
def delete_trainer(trainer_id):
    if trainer_id not in DB["trainers"]:
        return jsonify({"error": "Not found"}), 404
    del DB["trainers"][trainer_id]
    save_collection("trainers")
    return jsonify({"deleted": trainer_id})


# ─────────────────────────────────────────────
#  API – MEMBERSHIPS
# ─────────────────────────────────────────────

@app.route("/api/memberships", methods=["GET"])
def get_memberships():
    memberships = list(DB["memberships"].values())
    for ms in memberships:
        member = DB["members"].get(ms["member_id"])
        ms["member_name"] = member["full_name"] if member else "Unknown"
    return jsonify(memberships)


@app.route("/api/memberships", methods=["POST"])
def create_membership():
    data = request.json
    if data["member_id"] not in DB["members"]:
        return jsonify({"error": "Member not found"}), 404
    if data["plan_key"] not in DB["plans"]:
        return jsonify({"error": "Invalid plan"}), 400
    
    ms_id = new_id("MS", DB["memberships"])
    plan_key = data["plan_key"]
    plan = DB["plans"][plan_key]
    start_date = data.get("start_date") or date.today().isoformat()
    end_date = (date.fromisoformat(start_date) + timedelta(days=plan["duration_days"])).isoformat()
    
    ms = {
        "membership_id": ms_id,
        "member_id": data["member_id"],
        "plan_key": plan_key,
        "plan_name": plan["name"],
        "price": plan["price"],
        "start_date": start_date,
        "end_date": end_date,
        "sessions_included": plan["sessions"],
        "status": "active" if date.today() <= date.fromisoformat(end_date) else "expired",
        "days_remaining": (date.fromisoformat(end_date) - date.today()).days,
    }
    
    DB["memberships"][ms_id] = ms
    save_collection("memberships")
    return jsonify(ms), 201


@app.route("/api/memberships/plans", methods=["GET"])
def get_plans():
    return jsonify(DB["plans"])


@app.route("/api/plans", methods=["GET"])
def get_all_plans():
    """Get all membership plans"""
    return jsonify(DB["plans"])


@app.route("/api/plans", methods=["POST"])
def create_plan():
    """Create a new membership plan"""
    data = request.json
    
    # Validate required fields
    if not data.get("name") or data.get("price") is None or not data.get("duration_days"):
        return jsonify({"error": "Missing required fields: name, price, duration_days"}), 400
    
    # Generate a simple plan key from the name
    plan_key = data["name"].lower().replace(" ", "_")
    
    # Check if plan already exists
    if plan_key in DB["plans"]:
        return jsonify({"error": "Plan already exists"}), 409
    
    # Create new plan
    new_plan = {
        "name": data["name"],
        "price": int(data["price"]),
        "duration_days": int(data["duration_days"]),
        "sessions": int(data.get("sessions", 0)),
        "description": data.get("description", ""),
    }
    
    DB["plans"][plan_key] = new_plan
    save_collection("plans")
    return jsonify({"plan_key": plan_key, **new_plan}), 201


@app.route("/api/plans/<plan_key>", methods=["PUT"])
def update_plan(plan_key):
    """Update a membership plan"""
    if plan_key not in DB["plans"]:
        return jsonify({"error": "Plan not found"}), 404
    
    data = request.json
    plan = DB["plans"][plan_key]
    
    # Update plan details
    if "name" in data:
        plan["name"] = data["name"]
    if "price" in data:
        plan["price"] = int(data["price"])
    if "duration_days" in data:
        plan["duration_days"] = int(data["duration_days"])
    if "sessions" in data:
        plan["sessions"] = int(data["sessions"])
    if "description" in data:
        plan["description"] = data["description"]
    
    save_collection("plans")
    return jsonify(plan)


@app.route("/api/plans/<plan_key>", methods=["DELETE"])
def delete_plan(plan_key):
    """Delete a membership plan"""
    if plan_key not in DB["plans"]:
        return jsonify({"error": "Plan not found"}), 404
    
    # Check if plan is in use
    for ms in DB["memberships"].values():
        if ms.get("plan_key") == plan_key:
            return jsonify({"error": "Cannot delete plan in use by active memberships"}), 409
    
    deleted_plan = DB["plans"].pop(plan_key)
    save_collection("plans")
    return jsonify({"message": f"Plan '{deleted_plan['name']}' deleted successfully"})


# ─────────────────────────────────────────────
#  SESSION PRICING ENDPOINTS
# ─────────────────────────────────────────────

@app.route("/api/session-pricing", methods=["GET"])
def get_session_pricing():
    """Get all session pricing"""
    try:
        # Ensure session_prices data exists and has correct structure
        if "session_prices" not in DB or not DB["session_prices"]:
            DB["session_prices"] = {
                "morning": {"price": 40, "hours": "8 AM - 12 PM"},
                "afternoon": {"price": 60, "hours": "1 PM - 6 PM"},
                "night": {"price": 60, "hours": "7 PM - 10 PM"},
            }
            save_collection("session_prices")
        return jsonify(DB["session_prices"])
    except Exception as e:
        print(f"Error in get_session_pricing: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/session-pricing/<session_type>", methods=["PUT"])
def update_session_pricing(session_type):
    """Update pricing for a session type"""
    try:
        if session_type not in DB["session_prices"]:
            return jsonify({"error": "Session type not found"}), 404
        
        data = request.json
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        session = DB["session_prices"][session_type]
        
        # Update price if provided
        if "price" in data:
            session["price"] = int(data["price"])
        
        # Update hours if provided
        if "hours" in data:
            session["hours"] = str(data["hours"])
        
        save_collection("session_prices")
        return jsonify(session)
    except ValueError as e:
        return jsonify({"error": f"Invalid data type: {str(e)}"}), 400
    except Exception as e:
        print(f"Error in update_session_pricing: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/memberships/<membership_id>", methods=["PUT"])
def update_membership(membership_id):
    ms = DB["memberships"].get(membership_id)
    if not ms:
        return jsonify({"error": "Membership not found"}), 404
    
    data = request.json
    
    # Update plan if provided
    if "plan_key" in data:
        plan_key = data["plan_key"]
        if plan_key not in DB["plans"]:
            return jsonify({"error": "Invalid plan"}), 400
        plan = DB["plans"][plan_key]
        ms["plan_key"] = plan_key
        ms["plan_name"] = plan["name"]
        ms["price"] = plan["price"]
        ms["duration_days"] = plan["duration_days"]
        ms["sessions_included"] = plan["sessions"]
    
    # Update start date if provided
    if "start_date" in data:
        ms["start_date"] = data["start_date"]
    
    # Recalculate end date
    if "start_date" in data or "plan_key" in data:
        start = date.fromisoformat(ms["start_date"])
        ms["end_date"] = (start + timedelta(days=ms["duration_days"])).isoformat()
        ms["status"] = "active" if date.today() <= date.fromisoformat(ms["end_date"]) else "expired"
    
    save_collection("memberships")
    return jsonify(ms)


@app.route("/api/memberships/<membership_id>", methods=["DELETE"])
def delete_membership(membership_id):
    if membership_id not in DB["memberships"]:
        return jsonify({"error": "Membership not found"}), 404
    del DB["memberships"][membership_id]
    save_collection("memberships")
    return jsonify({"deleted": membership_id})


# ─────────────────────────────────────────────
#  API – ATTENDANCE
# ─────────────────────────────────────────────

@app.route("/api/attendance", methods=["GET"])
def get_attendance():
    records = list(DB["attendance"].values())
    for r in records:
        # Check if it's a walk-in visitor (ID starts with WI-)
        if r["member_id"].startswith("WI-"):
            # For walk-ins, member_name should already be set in the attendance record
            if "member_name" not in r or not r["member_name"]:
                # Fallback: try to get from walk_ins collection
                walk_in = DB.get("walk_ins", {}).get(r["member_id"], {})
                r["member_name"] = walk_in.get("visitor_name", "Unknown")
            r["photo_url"] = ""  # Walk-ins don't have photos
        else:
            # Regular member lookup
            member = DB["members"].get(r["member_id"])
            r["member_name"] = member["full_name"] if member else "Unknown"
            r["photo_url"] = member["photo_url"] if member else ""
    records.sort(key=lambda x: x["check_in_time"], reverse=True)
    return jsonify(records)


@app.route("/api/attendance/checkin", methods=["POST"])
def check_in():
    data = request.json
    member_id = data.get("member_id")
    if member_id not in DB["members"]:
        return jsonify({"error": "Member not found"}), 404

    # Check if already checked in without checking out
    for rec in DB["attendance"].values():
        if rec["member_id"] == member_id and rec["check_out_time"] is None:
            return jsonify({"error": "Member already checked in"}), 409

    att_id = new_id("ATT", DB["attendance"])
    att = Attendance(att_id, member_id, notes=data.get("notes", ""))
    DB["attendance"][att_id] = att.to_dict()
    save_collection("attendance")
    member = DB["members"][member_id]
    result = att.to_dict()
    result["member_name"] = member["full_name"]
    return jsonify(result), 201


@app.route("/api/attendance/checkout/<attendance_id>", methods=["PUT"])
def check_out(attendance_id):
    rec = DB["attendance"].get(attendance_id)
    if not rec:
        return jsonify({"error": "Record not found"}), 404
    if rec["check_out_time"]:
        return jsonify({"error": "Already checked out"}), 409
    rec["check_out_time"] = datetime.now().isoformat()
    t1 = datetime.fromisoformat(rec["check_in_time"])
    t2 = datetime.fromisoformat(rec["check_out_time"])
    rec["duration_minutes"] = int((t2 - t1).total_seconds() / 60)
    save_collection("attendance")
    return jsonify(rec)


@app.route("/api/attendance/<attendance_id>", methods=["DELETE"])
def delete_attendance(attendance_id):
    if attendance_id not in DB["attendance"]:
        return jsonify({"error": "Record not found"}), 404
    member_name = DB["attendance"][attendance_id].get("member_name", "Unknown")
    del DB["attendance"][attendance_id]
    save_collection("attendance")
    return jsonify({"deleted": attendance_id, "message": f"Attendance record for {member_name} deleted"})


@app.route("/api/attendance/active", methods=["GET"])
def active_checkins():
    active = [r for r in DB["attendance"].values() if r["check_out_time"] is None]
    for r in active:
        # Check if it's a walk-in visitor (ID starts with WI-)
        if r["member_id"].startswith("WI-"):
            # For walk-ins, member_name should already be set in the attendance record
            if "member_name" not in r or not r["member_name"]:
                # Fallback: try to get from walk_ins collection
                walk_in = DB.get("walk_ins", {}).get(r["member_id"], {})
                r["member_name"] = walk_in.get("visitor_name", "Unknown")
            r["photo_url"] = ""  # Walk-ins don't have photos
        else:
            # Regular member lookup
            member = DB["members"].get(r["member_id"])
            r["member_name"] = member["full_name"] if member else "Unknown"
            r["photo_url"] = member["photo_url"] if member else ""
    return jsonify(active)


@app.route("/api/attendance/walkin-checkin", methods=["POST"])
def walkin_checkin():
    """Check in a walk-in visitor with session-based pricing"""
    data = request.json
    visitor_name = data.get("visitor_name", "").strip()
    visitor_phone = data.get("visitor_phone", "").strip()
    session_type = data.get("session_type", "").strip()  # morning, afternoon, night
    notes = data.get("notes", "").strip()
    
    if not visitor_name:
        return jsonify({"error": "Visitor name is required"}), 400
    
    if not session_type or session_type not in DB["session_prices"]:
        return jsonify({"error": "Invalid session type"}), 400
    
    # Get pricing from DB
    session_info = DB["session_prices"].get(session_type, {})
    session_price = session_info.get("price", 0)
    session_hours = session_info.get("hours", "")
    
    # Create temporary walk-in member (prefixed with WI- for walk-in)
    wi_member_id = f"WI-{new_id('WI', {})}"
    
    # Store walk-in visitor info
    if "walk_ins" not in DB:
        DB["walk_ins"] = {}
    
    DB["walk_ins"][wi_member_id] = {
        "walk_in_id": wi_member_id,
        "visitor_name": visitor_name,
        "visitor_phone": visitor_phone,
        "session_type": session_type,
        "session_hours": session_hours,
        "price": session_price,
        "created_at": datetime.now().isoformat(),
    }
    
    # Create attendance record
    att_id = new_id("ATT", DB["attendance"])
    att_notes = f"Day Pass ({session_type.title()}: {session_hours}) - ₱{session_price}"
    if notes:
        att_notes += f" | {notes}"
    
    att = Attendance(att_id, wi_member_id, notes=att_notes)
    att_dict = att.to_dict()
    att_dict["member_name"] = visitor_name
    att_dict["is_walkin"] = True
    att_dict["visitor_phone"] = visitor_phone
    att_dict["session_type"] = session_type
    att_dict["session_price"] = session_price
    att_dict["session_hours"] = session_hours
    
    DB["attendance"][att_id] = att_dict
    save_collection("attendance")
    
    # Log to walk_ins collection (for tracking day pass revenue)
    save_collection_if_needed("walk_ins")
    
    result = att_dict.copy()
    result["visitor_name"] = visitor_name
    result["message"] = f"Walk-in Day Pass ({session_type.title()}) - ₱{session_price}"
    return jsonify(result), 201


def save_collection_if_needed(collection_name):
    """Save a collection to JSON file if it exists in DB"""
    if collection_name not in DB:
        return
    try:
        path = os.path.join(DB_DIR, f'{collection_name}.json')
        with open(path, 'w') as f:
            json.dump(DB[collection_name], f, indent=2)
    except Exception as e:
        print(f"Error saving {collection_name}: {e}")


# ─────────────────────────────────────────────
#  API – SESSIONS
# ─────────────────────────────────────────────

@app.route("/api/sessions", methods=["GET"])
def get_sessions():
    sessions = list(DB["sessions"].values())
    for s in sessions:
        member = DB["members"].get(s["member_id"])
        trainer = DB["trainers"].get(s["trainer_id"])
        s["member_name"] = member["full_name"] if member else "Unknown"
        s["trainer_name"] = trainer["full_name"] if trainer else "Unknown"
    sessions.sort(key=lambda x: (x["session_date"], x["session_time"]))
    return jsonify(sessions)


@app.route("/api/sessions", methods=["POST"])
def create_session():
    data = request.json
    if data["member_id"] not in DB["members"]:
        return jsonify({"error": "Member not found"}), 404
    if data["trainer_id"] not in DB["trainers"]:
        return jsonify({"error": "Trainer not found"}), 404
    ses_id = new_id("SES", DB["sessions"])
    session = Session(
        ses_id,
        data["member_id"], data["trainer_id"],
        data["session_date"], data["session_time"],
        duration_minutes=int(data.get("duration_minutes", 60)),
        focus=data.get("focus", ""),
        notes=data.get("notes", ""),
    )
    DB["sessions"][ses_id] = session.to_dict()
    save_collection("sessions")
    result = session.to_dict()
    result["member_name"] = DB["members"][data["member_id"]]["full_name"]
    result["trainer_name"] = DB["trainers"][data["trainer_id"]]["full_name"]
    return jsonify(result), 201


@app.route("/api/sessions/<session_id>/status", methods=["PUT"])
def update_session_status(session_id):
    ses = DB["sessions"].get(session_id)
    if not ses:
        return jsonify({"error": "Session not found"}), 404
    data = request.json
    if data.get("status") in Session.STATUS_CHOICES:
        ses["status"] = data["status"]
    save_collection("sessions")
    return jsonify(ses)


@app.route("/api/sessions/<session_id>", methods=["PUT"])
def update_session(session_id):
    ses = DB["sessions"].get(session_id)
    if not ses:
        return jsonify({"error": "Session not found"}), 404
    
    data = request.json
    
    # Update session details
    if "session_date" in data:
        ses["session_date"] = data["session_date"]
    if "session_time" in data:
        ses["session_time"] = data["session_time"]
    if "duration_minutes" in data:
        ses["duration_minutes"] = int(data["duration_minutes"])
    if "focus" in data:
        ses["focus"] = data["focus"]
    if "notes" in data:
        ses["notes"] = data["notes"]
    
    save_collection("sessions")
    return jsonify(ses)


@app.route("/api/sessions/<session_id>", methods=["DELETE"])
def delete_session(session_id):
    if session_id not in DB["sessions"]:
        return jsonify({"error": "Not found"}), 404
    del DB["sessions"][session_id]
    save_collection("sessions")
    return jsonify({"deleted": session_id})


# ─────────────────────────────────────────────
#  API – STATS
# ─────────────────────────────────────────────

@app.route("/api/stats", methods=["GET"])
def get_stats():
    return jsonify(stats())


@app.route("/api/analytics", methods=["GET"])
def get_analytics():
    today = date.today().isoformat()
    thirty_days_ago = (date.today() - timedelta(days=30)).isoformat()
    
    # Membership breakdown
    membership_breakdown = {}
    for ms in DB["memberships"].values():
        plan = ms["plan_name"]
        membership_breakdown[plan] = membership_breakdown.get(plan, 0) + 1
    
    # Attendance trends (last 30 days)
    attendance_by_date = {}
    for att in DB["attendance"].values():
        att_date = att["check_in_time"][:10]
        if att_date >= thirty_days_ago:
            attendance_by_date[att_date] = attendance_by_date.get(att_date, 0) + 1
    
    # Revenue by plan
    revenue_by_plan = {}
    for ms in DB["memberships"].values():
        plan = ms["plan_name"]
        revenue_by_plan[plan] = revenue_by_plan.get(plan, 0) + ms["price"]
    
    # Session status breakdown
    session_status = {}
    for s in DB["sessions"].values():
        status = s["status"]
        session_status[status] = session_status.get(status, 0) + 1
    
    # Trainer performance (sessions conducted)
    trainer_performance = {}
    for s in DB["sessions"].values():
        if s["status"] == "completed":
            trainer_id = s["trainer_id"]
            trainer = DB["trainers"].get(trainer_id)
            if trainer:
                trainer_performance[trainer["full_name"]] = trainer_performance.get(trainer["full_name"], 0) + 1
    
    # Peak hours (based on check-in times)
    peak_hours = {}
    for att in DB["attendance"].values():
        hour = att["check_in_time"][11:13]
        peak_hours[hour] = peak_hours.get(hour, 0) + 1
    
    # Average session duration
    durations = [a["duration_minutes"] for a in DB["attendance"].values() if a["duration_minutes"]]
    avg_duration = sum(durations) / len(durations) if durations else 0
    
    return jsonify({
        "membership_breakdown": membership_breakdown,
        "attendance_trends": sorted(attendance_by_date.items()),
        "revenue_by_plan": revenue_by_plan,
        "session_status": session_status,
        "trainer_performance": trainer_performance,
        "peak_hours": peak_hours,
        "average_session_duration": round(avg_duration, 1),
        "total_stats": stats(),
    })


if __name__ == "__main__":
    # Load data from JSON files on startup
    load_db()
    app.run(debug=True, port=5000)

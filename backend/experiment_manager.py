# experiment_manager.py - 实验管理核心API

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from enum import Enum
import uuid
import os

app = FastAPI(title="实训平台 - 实验管理API")

JUPYTER_TOKEN = os.getenv("JUPYTER_TOKEN", "training2024")

# 教师账号列表
TEACHER_ACCOUNTS = [
    'teacher_001',
    'teacher_002',
    'teacher_003',
    'teacher_004',
    'teacher_005'
]

def is_teacher(username: str) -> bool:
    """判断用户是否为教师"""
    return username in TEACHER_ACCOUNTS

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 数据模型 ====================

class DifficultyLevel(str, Enum):
    BEGINNER = "初级"
    INTERMEDIATE = "中级"
    ADVANCED = "高级"

class ExperimentStatus(str, Enum):
    NOT_STARTED = "未开始"
    IN_PROGRESS = "进行中"
    SUBMITTED = "已提交"
    GRADED = "已评分"

class Experiment(BaseModel):
    id: str = None
    title: str
    description: Optional[str] = None
    difficulty: DifficultyLevel = DifficultyLevel.BEGINNER
    tags: List[str] = []
    notebook_path: Optional[str] = None
    resources: dict = {"cpu": 1.0, "memory": "2G", "storage": "1G"}
    deadline: Optional[datetime] = None
    created_at: datetime = None
    created_by: str
    published: bool = True  # 是否发布给学生
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class StudentExperiment(BaseModel):
    id: str = None
    experiment_id: str
    student_id: str
    status: ExperimentStatus = ExperimentStatus.NOT_STARTED
    start_time: Optional[datetime] = None
    submit_time: Optional[datetime] = None
    notebook_content: Optional[str] = None
    score: Optional[float] = None
    ai_feedback: Optional[str] = None
    teacher_comment: Optional[str] = None

class SubmitExperimentRequest(BaseModel):
    notebook_content: str

# ==================== 模拟数据库 ====================
# 生产环境应使用 PostgreSQL + SQLAlchemy

experiments_db = {}
student_experiments_db = {}

# ==================== 初始化数据 ====================
from datetime import timedelta

@app.on_event("startup")
async def startup_event():
    """服务启动时初始化数据"""
    if not experiments_db:
        print("初始化实验数据...")
        initial_experiments = [
            {
                "title": "Python 基础语法练习",
                "description": "本实验旨在帮助你熟悉 Python 的基本语法，包括变量、数据类型、控制流等。",
                "difficulty": "初级",
                "tags": ["Python", "基础", "语法"],
                "notebook_path": "course/python-basics.ipynb",
                "resources": {"cpu": 1.0, "memory": "1G", "storage": "512M"},
                "deadline": datetime.now() + timedelta(days=7),
                "created_by": "teacher_001",
                "published": True
            },
            {
                "title": "Pandas 数据分析入门",
                "description": "学习使用 Pandas 库进行基本的数据处理和分析操作，包括 DataFrame 的创建、索引、过滤等。",
                "difficulty": "中级",
                "tags": ["Data Science", "Pandas", "数据分析"],
                "notebook_path": "course/pandas-intro.ipynb",
                "resources": {"cpu": 1.0, "memory": "2G", "storage": "1G"},
                "deadline": datetime.now() + timedelta(days=14),
                "created_by": "teacher_001",
                "published": True
            },
            {
                "title": "机器学习模型训练实战",
                "description": "使用 Scikit-learn 构建一个简单的分类模型，并在真实数据集上进行训练和评估。",
                "difficulty": "高级",
                "tags": ["Machine Learning", "Scikit-learn", "AI"],
                "notebook_path": "course/ml-training.ipynb",
                "resources": {"cpu": 2.0, "memory": "4G", "storage": "2G"},
                "deadline": datetime.now() + timedelta(days=21),
                "created_by": "teacher_001",
                "published": True
            }
        ]
        
        for exp_data in initial_experiments:
            exp = Experiment(**exp_data)
            exp.id = str(uuid.uuid4())
            exp.created_at = datetime.now()
            experiments_db[exp.id] = exp
            print(f"已创建实验: {exp.title} (发布状态: {exp.published})")

# ==================== API端点 ====================

@app.get("/")
def root():
    return {"message": "实训平台 API", "version": "1.0.0"}

# ---------- 角色验证 ----------

@app.get("/api/check-role")
async def check_role(username: str):
    """检查用户角色"""
    return {
        "username": username,
        "role": "teacher" if is_teacher(username) else "student"
    }

# ---------- 实验管理 ----------

@app.post("/api/experiments", response_model=Experiment)
async def create_experiment(experiment: Experiment):
    """创建新实验"""
    experiment.id = str(uuid.uuid4())
    experiment.created_at = datetime.now()
    experiments_db[experiment.id] = experiment
    return experiment

@app.get("/api/experiments", response_model=List[Experiment])
async def list_experiments(
    difficulty: Optional[DifficultyLevel] = None,
    tag: Optional[str] = None,
    username: Optional[str] = None
):
    """获取实验列表（支持筛选）"""
    experiments = list (experiments_db.values())
    
    # 学生只能看到已发布的实验
    if username and not is_teacher(username):
        experiments = [e for e in experiments if e.published]
    
    if difficulty:
        experiments = [e for e in experiments if e.difficulty == difficulty]
    
    if tag:
        experiments = [e for e in experiments if tag in e.tags]
    
    return experiments

@app.get("/api/experiments/{experiment_id}", response_model=Experiment)
async def get_experiment(experiment_id: str):
    """获取实验详情"""
    if experiment_id not in experiments_db:
        raise HTTPException(status_code=404, detail="实验不存在")
    return experiments_db[experiment_id]

@app.put("/api/experiments/{experiment_id}", response_model=Experiment)
async def update_experiment(experiment_id: str, experiment: Experiment):
    """更新实验"""
    if experiment_id not in experiments_db:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    experiment.id = experiment_id
    experiments_db[experiment_id] = experiment
    return experiment

@app.delete("/api/experiments/{experiment_id}")
async def delete_experiment(experiment_id: str):
    """删除实验"""
    if experiment_id not in experiments_db:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    del experiments_db[experiment_id]
    return {"message": "实验已删除"}

# ---------- 学生实验管理 ----------

@app.post("/api/student-experiments/start/{experiment_id}")
async def start_experiment(experiment_id: str, student_id: str):
    """学生开始实验"""
    if experiment_id not in experiments_db:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    # Create a personalized notebook file for the student
    experiment = experiments_db[experiment_id]
    user_notebook_name = f"{student_id}_{experiment_id[:8]}.ipynb"
    user_notebook_path = os.path.join("/home/jovyan/work", user_notebook_name)
    
    # Ensure work directory exists
    os.makedirs("/home/jovyan/work", exist_ok=True)
    
    # 1. Try to copy from course template
    template_path = ""
    if experiment.notebook_path:
        template_path = os.path.join("/home/jovyan", experiment.notebook_path)
    
    if template_path and os.path.exists(template_path):
        try:
            with open(template_path, 'r', encoding='utf-8') as src, open(user_notebook_path, 'w', encoding='utf-8') as dst:
                dst.write(src.read())
            print(f"Copied template from {template_path} to {user_notebook_path}")
        except Exception as e:
            print(f"Error copying template: {e}")
            # Fallback to creating a new empty notebook
            _create_empty_notebook(user_notebook_path)
    else:
        # 2. If no template, create a new empty notebook
        print(f"Template not found at {template_path}, creating empty notebook")
        _create_empty_notebook(user_notebook_path)

    student_exp = StudentExperiment(
        id=str(uuid.uuid4()),
        experiment_id=experiment_id,
        student_id=student_id,
        status=ExperimentStatus.IN_PROGRESS,
        start_time=datetime.now(),
        notebook_content=user_notebook_name # Store the filename for later reference
    )
    
    student_experiments_db[student_exp.id] = student_exp
    
    return {
        "student_experiment_id": student_exp.id,
        "jupyter_url": f"http://localhost:8888/doc/tree/work/{user_notebook_name}?token={JUPYTER_TOKEN}",
        "message": "实验环境已启动"
    }

def _create_empty_notebook(path):
    import json
    content = {
        "cells": [],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5
    }
    try:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(content))
    except Exception as e:
        print(f"Error creating empty notebook: {e}")

@app.post("/api/student-experiments/{student_exp_id}/submit")
async def submit_experiment(
    student_exp_id: str,
    submission: SubmitExperimentRequest
):
    """提交实验"""
    if student_exp_id not in student_experiments_db:
        raise HTTPException(status_code=404, detail="学生实验记录不存在")
    
    student_exp = student_experiments_db[student_exp_id]
    
    # Strategy: Find the most recently modified .ipynb file in the work directory
    # This handles cases where student edited a different file than assigned
    work_dir = "/home/jovyan/work"
    
    try:
        # Find all ipynb files in work directory
        ipynb_files = []
        if os.path.exists(work_dir):
            for filename in os.listdir(work_dir):
                if filename.endswith('.ipynb') and not filename.startswith('.'):
                    filepath = os.path.join(work_dir, filename)
                    mtime = os.path.getmtime(filepath)
                    ipynb_files.append((filepath, mtime, filename))
        
        if ipynb_files:
            # Sort by modification time, newest first
            ipynb_files.sort(key=lambda x: x[1], reverse=True)
            newest_file = ipynb_files[0][0]
            newest_filename = ipynb_files[2][2] if len(ipynb_files) > 2 else ipynb_files[0][2]
            
            print(f"Found {len(ipynb_files)} notebook files. Using newest: {newest_file}")
            
            with open(newest_file, 'r', encoding='utf-8') as f:
                student_exp.notebook_content = f.read()
            print(f"Read content from file: {newest_file} ({len(student_exp.notebook_content)} chars)")
        else:
            # Fallback to assigned filename
            notebook_filename = student_exp.notebook_content if (student_exp.notebook_content and student_exp.notebook_content.endswith('.ipynb')) else None
            if not notebook_filename:
                notebook_filename = f"{student_exp.student_id}_{student_exp.experiment_id[:8]}.ipynb"
            
            file_path = os.path.join(work_dir, notebook_filename)
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    student_exp.notebook_content = f.read()
            else:
                student_exp.notebook_content = f"Error: No notebook files found in {work_dir}"
                
    except Exception as e:
        student_exp.notebook_content = f"Error reading notebooks: {str(e)}"
        print(f"Error reading notebooks: {e}")

    student_exp.status = ExperimentStatus.SUBMITTED
    student_exp.submit_time = datetime.now()
    
    return {
        "message": "实验已提交",
        "submit_time": student_exp.submit_time
    }

@app.get("/api/student-experiments/my-experiments/{student_id}")
async def get_student_experiments(student_id: str):
    """获取学生的所有实验"""
    student_exps = [
        exp for exp in student_experiments_db.values()
        if exp.student_id == student_id
    ]
    return student_exps

@app.get("/api/student-experiments/{student_exp_id}")
async def get_student_experiment_detail(student_exp_id: str):
    """获取学生实验详情"""
    if student_exp_id not in student_experiments_db:
        raise HTTPException(status_code=404, detail="学生实验记录不存在")
    return student_experiments_db[student_exp_id]

@app.get("/api/student/courses-with-status")
async def get_student_courses_with_status(student_id: str):
    """获取学生的课程列表及完成状态"""
    # 获取所有已发布的课程
    published_courses = [
        exp for exp in experiments_db.values()
        if exp.published
    ]
    
    # 获取该学生的所有实验记录
    student_records = {
        exp.experiment_id: exp
        for exp in student_experiments_db.values()
        if exp.student_id == student_id
    }
    
    # 组合数据
    courses_with_status = []
    for course in published_courses:
        record = student_records.get(course.id)
        courses_with_status.append({
            "course": course,
            "status": record.status.value if record else "未开始",
            "start_time": record.start_time if record else None,
            "submit_time": record.submit_time if record else None,
            "score": record.score if record else None,
            "student_exp_id": record.id if record else None
        })
    
    return courses_with_status

# ---------- 教师功能 ----------

@app.get("/api/teacher/experiments/{experiment_id}/submissions")
async def get_experiment_submissions(experiment_id: str):
    """教师查看某个实验的所有提交"""
    submissions = [
        exp for exp in student_experiments_db.values()
        if exp.experiment_id == experiment_id
    ]
    return submissions

@app.post("/api/teacher/grade/{student_exp_id}")
async def grade_experiment(
    student_exp_id: str,
    score: float,
    comment: Optional[str] = None
):
    """教师评分"""
    if student_exp_id not in student_experiments_db:
        raise HTTPException(status_code=404, detail="学生实验记录不存在")
    
    if not (0 <= score <= 100):
        raise HTTPException(status_code=400, detail="分数必须在0-100之间")
    
    student_exp = student_experiments_db[student_exp_id]
    student_exp.score = score
    student_exp.teacher_comment = comment
    student_exp.status = ExperimentStatus.GRADED
    
    return {
        "message": "评分成功",
        "score": score
    }

# ---------- 教师课程管理 ----------

@app.get("/api/teacher/courses")
async def get_teacher_courses(teacher_username: str):
    """获取教师创建的所有课程"""
    if not is_teacher(teacher_username):
        raise HTTPException(status_code=403, detail="权限不足")
    
    courses = [
        exp for exp in experiments_db.values()
        if exp.created_by == teacher_username
    ]
    return courses

@app.patch("/api/teacher/courses/{course_id}/publish")
async def toggle_course_publish(course_id: str, teacher_username: str, published: bool):
    """发布/取消发布课程"""
    if not is_teacher(teacher_username):
        raise HTTPException(status_code=403, detail="权限不足")
    
    if course_id not in experiments_db:
        raise HTTPException(status_code=404, detail="课程不存在")
    
    course = experiments_db[course_id]
    if course.created_by != teacher_username:
        raise HTTPException(status_code=403, detail="只能管理自己创建的课程")
    
    course.published = published
    return {
        "message": f"课程已{'发布' if published else '取消发布'}",
        "published": published
    }

@app.get("/api/teacher/progress")
async def get_all_student_progress(teacher_username: str):
    """查看所有学生进度"""
    if not is_teacher(teacher_username):
        raise HTTPException(status_code=403, detail="权限不足")
    
    # 获取该教师所有课程的学生实验记录
    teacher_courses = [
        exp.id for exp in experiments_db.values()
        if exp.created_by == teacher_username
    ]
    
    progress = [
        {
            "student_id": exp.student_id,
            "experiment_id": exp.experiment_id,
            "status": exp.status.value,
            "start_time": exp.start_time,
            "submit_time": exp.submit_time,
            "score": exp.score
        }
        for exp in student_experiments_db.values()
        if exp.experiment_id in teacher_courses
    ]
    
    return progress

@app.get("/api/teacher/statistics")
async def get_statistics():
    """获取统计数据"""
    total_experiments = len(experiments_db)
    total_submissions = len(student_experiments_db)
    
    status_count = {}
    for exp in student_experiments_db.values():
        status_count[exp.status.value] = status_count.get(exp.status.value, 0) + 1
    
    return {
        "total_experiments": total_experiments,
        "total_submissions": total_submissions,
        "status_distribution": status_count
    }

# ==================== 附件管理 ====================

from fastapi import UploadFile, File
from fastapi.responses import FileResponse
import shutil

class Attachment(BaseModel):
    id: str
    experiment_id: str
    filename: str
    file_path: str
    content_type: str
    size: int
    created_at: datetime

attachments_db = {}
UPLOAD_DIR = "/app/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/api/teacher/experiments/{experiment_id}/attachments")
async def upload_attachments(
    experiment_id: str,
    files: List[UploadFile] = File(...)
):
    """上传附件"""
    if experiment_id not in experiments_db:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    uploaded_files = []
    
    for file in files:
        # Generate unique ID and filename
        att_id = str(uuid.uuid4())
        # Prevent filename collision
        safe_filename = file.filename.replace(" ", "_")
        file_path = os.path.join(UPLOAD_DIR, f"{att_id}_{safe_filename}")
        
        # Save to disk
        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            print(f"Error saving file {file.filename}: {e}")
            continue
            
        # Create metadata
        attachment = Attachment(
            id=att_id,
            experiment_id=experiment_id,
            filename=file.filename,
            file_path=file_path,
            content_type=file.content_type or "application/octet-stream",
            size=os.path.getsize(file_path),
            created_at=datetime.now()
        )
        
        attachments_db[att_id] = attachment
        uploaded_files.append(attachment)
    
    return uploaded_files

@app.get("/api/experiments/{experiment_id}/attachments", response_model=List[Attachment])
async def list_attachments(experiment_id: str):
    """获取实验附件列表"""
    return [
        att for att in attachments_db.values()
        if att.experiment_id == experiment_id
    ]

@app.get("/api/attachments/{attachment_id}/download")
async def download_attachment(attachment_id: str):
    """下载附件"""
    if attachment_id not in attachments_db:
        raise HTTPException(status_code=404, detail="附件不存在")
    
    att = attachments_db[attachment_id]
    if not os.path.exists(att.file_path):
        raise HTTPException(status_code=404, detail="文件物理路径不存在")
        
    is_pdf = att.content_type == "application/pdf" or att.filename.lower().endswith(".pdf")
    content_disposition = "inline" if is_pdf else "attachment"
    
    # Ensure Content-Type is correct for PDF if detected by extension
    media_type = "application/pdf" if is_pdf else att.content_type
    
    # Use ASCII filename for inline display to prevent header encoding issues in some browsers
    response_filename = "document.pdf" if is_pdf else att.filename
    
    return FileResponse(
        path=att.file_path,
        filename=response_filename,
        media_type=media_type,
        content_disposition_type=content_disposition
    )

# ==================== AI集成接口 ====================

@app.post("/api/ai/code-review")
async def ai_code_review(code: str, language: str = "python"):
    """AI代码审查"""
    # 这里集成AI模型进行代码审查
    # 示例返回
    return {
        "issues": [
            {"line": 5, "type": "warning", "message": "变量名不规范"},
            {"line": 12, "type": "error", "message": "缺少异常处理"}
        ],
        "suggestions": [
            "建议添加类型注解",
            "考虑使用列表推导式优化性能"
        ],
        "overall_score": 85
    }

@app.post("/api/ai/explain-code")
async def ai_explain_code(code: str):
    """AI代码解释"""
    return {
        "explanation": "这段代码实现了...",
        "key_concepts": ["循环", "条件判断", "列表操作"],
        "complexity": "O(n)"
    }

@app.post("/api/ai/debug-help")
async def ai_debug_help(code: str, error_message: str):
    """AI调试帮助"""
    return {
        "possible_causes": [
            "数组越界",
            "类型不匹配"
        ],
        "suggestions": [
            "检查循环索引范围",
            "使用try-except捕获异常"
        ],
        "fixed_code": "# 修复后的代码..."
    }

@app.post("/api/ai/chat")
async def ai_chat(question: str, context: Optional[str] = None):
    """AI问答助手"""
    return {
        "answer": "根据你的问题...",
        "related_topics": ["Python基础", "数据结构"],
        "references": ["官方文档链接"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

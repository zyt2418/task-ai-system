from flask import Flask, render_template, request, jsonify, send_from_directory
from database import get_database
from ai_service import get_ai_service
from config import config
import json
import os

# 初始化Flask应用
app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY

# 初始化服务
db = get_database(config.DATABASE_PATH)
ai_service = get_ai_service()

# ==================== 页面路由 ====================

@app.route('/')
def index():
    """主页 - 显示任务列表"""
    return render_template('index.html')

@app.route('/health')
def health_check():
    """健康检查端点"""
    return jsonify({
        'status': 'healthy',
        'database': 'connected',
        'ai_service': 'loaded' if ai_service.is_loaded else 'mock_mode',
        'version': '1.0.0'
    })

# ==================== API路由 ====================

# --- 任务管理API ---

@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    """获取所有任务"""
    try:
        tasks = db.get_all_tasks()
        return jsonify({
            'success': True,
            'tasks': tasks,
            'count': len(tasks)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/tasks', methods=['POST'])
def create_task():
    """创建新任务"""
    try:
        data = request.json
        
        # 验证必要字段
        if not data.get('title'):
            return jsonify({
                'success': False,
                'error': '任务标题不能为空'
            }), 400
        
        # 创建任务
        task_id = db.create_task(
            title=data['title'],
            description=data.get('description', ''),
            status=data.get('status', 'pending'),
            priority=data.get('priority', 'medium'),
            tags=data.get('tags', [])
        )
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'message': '任务创建成功'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    """获取单个任务"""
    try:
        task = db.get_task(task_id)
        if task:
            return jsonify({
                'success': True,
                'task': task
            })
        else:
            return jsonify({
                'success': False,
                'error': '任务不存在'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    """更新任务"""
    try:
        data = request.json
        
        # 检查任务是否存在
        if not db.get_task(task_id):
            return jsonify({
                'success': False,
                'error': '任务不存在'
            }), 404
        
        # 更新任务
        success = db.update_task(task_id, **data)
        
        if success:
            return jsonify({
                'success': True,
                'message': '任务更新成功'
            })
        else:
            return jsonify({
                'success': False,
                'error': '更新失败'
            }), 400
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    """删除任务"""
    try:
        success = db.delete_task(task_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': '任务删除成功'
            })
        else:
            return jsonify({
                'success': False,
                'error': '任务不存在'
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/tasks/search', methods=['GET'])
def search_tasks():
    """搜索任务"""
    try:
        keyword = request.args.get('keyword', '')
        status = request.args.get('status', '')
        priority = request.args.get('priority', '')
        
        tasks = db.search_tasks(
            keyword=keyword,
            status=status,
            priority=priority
        )
        
        return jsonify({
            'success': True,
            'tasks': tasks,
            'count': len(tasks)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/tasks/stats', methods=['GET'])
def get_task_stats():
    """获取任务统计"""
    try:
        stats = db.get_stats()
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# --- AI功能API ---

@app.route('/api/ai/parse', methods=['POST'])
def ai_parse_task():
    """AI解析自然语言任务"""
    try:
        data = request.json
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({
                'success': False,
                'error': '请输入文本'
            }), 400
        
        # 调用AI服务
        task_data = ai_service.parse_natural_language(text)
        
        return jsonify({
            'success': True,
            'task': task_data,
            'original_text': text,
            'ai_mode': 'real' if ai_service.is_loaded else 'mock'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/ai/suggest-tags', methods=['POST'])
def ai_suggest_tags():
    """AI建议标签"""
    try:
        data = request.json
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({
                'success': False,
                'error': '请输入文本'
            }), 400
        
        # 调用AI服务
        tags = ai_service.suggest_tags(text)
        
        return jsonify({
            'success': True,
            'tags': tags,
            'original_text': text,
            'ai_mode': 'real' if ai_service.is_loaded else 'mock'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/ai/breakdown', methods=['POST'])
def ai_breakdown_task():
    """AI分解复杂任务"""
    try:
        data = request.json
        task_description = data.get('task_description', '').strip()
        
        if not task_description:
            return jsonify({
                'success': False,
                'error': '请输入任务描述'
            }), 400
        
        # 调用AI服务
        subtasks = ai_service.break_down_task(task_description)
        
        return jsonify({
            'success': True,
            'subtasks': subtasks,
            'original_task': task_description,
            'ai_mode': 'real' if ai_service.is_loaded else 'mock'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/ai/analyze', methods=['POST'])
def ai_analyze_task():
    """AI分析任务内容"""
    try:
        data = request.json
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({
                'success': False,
                'error': '请输入文本'
            }), 400
        
        # 调用AI服务
        analysis = ai_service.analyze_task_content(text)
        
        return jsonify({
            'success': True,
            'analysis': analysis,
            'original_text': text,
            'ai_mode': 'real' if ai_service.is_loaded else 'mock'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ==================== 静态文件路由 ====================

@app.route('/static/<path:filename>')
def static_files(filename):
    """提供静态文件"""
    return send_from_directory('static', filename)

# ==================== 错误处理 ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': '请求的资源不存在'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': '服务器内部错误'
    }), 500

# ==================== 启动应用 ====================

if __name__ == '__main__':
    # 显示启动信息
    print("=" * 50)
    print("🤖 AI任务管理系统启动中...")
    print(f"版本: 1.0.0")
    print(f"数据库: {config.DATABASE_PATH}")
    print(f"模型路径: {config.MODEL_PATH}")
    print(f"AI模式: {'真实模型' if ai_service.is_loaded else '模拟模式'}")
    print(f"服务器: http://{config.HOST}:{config.PORT}")
    print("=" * 50)
    
    # 运行Flask应用
    app.run(
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG,
        threaded=True
    )
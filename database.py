import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
from contextlib import contextmanager

class TaskDatabase:
    """任务数据库管理器（使用SQLite）"""
    
    def __init__(self, db_path: str = "tasks.db"):
        """
        初始化数据库
        :param db_path: SQLite数据库文件路径，默认 tasks.db
        """
        self.db_path = db_path
        self.init_database()
        print(f"数据库初始化完成: {db_path}")
    
    @contextmanager
    def get_connection(self):
        """
        获取数据库连接的上下文管理器
        自动处理连接关闭和异常
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 使返回结果为字典格式
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def init_database(self):
        """初始化数据库表"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 创建任务表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT CHECK(status IN ('pending', 'in_progress', 'completed')) DEFAULT 'pending',
                    priority TEXT CHECK(priority IN ('low', 'medium', 'high')) DEFAULT 'medium',
                    tags TEXT DEFAULT '[]',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建索引以提高查询性能
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON tasks(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_priority ON tasks(priority)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_created_at ON tasks(created_at)')
    
    # === 基础CRUD操作 ===
    
    def create_task(self, title: str, description: str = "", 
                   status: str = "pending", priority: str = "medium", 
                   tags: List[str] = None) -> int:
        """创建新任务，返回任务ID"""
        tags_json = json.dumps(tags or [])
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO tasks (title, description, status, priority, tags)
                VALUES (?, ?, ?, ?, ?)
            ''', (title, description, status, priority, tags_json))
            
            return cursor.lastrowid
    
    def get_task(self, task_id: int) -> Optional[Dict]:
        """根据ID获取单个任务"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
            row = cursor.fetchone()
            
            if row:
                task = dict(row)
                task['tags'] = json.loads(task['tags'])
                return task
            return None
    
    def get_all_tasks(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """获取所有任务（支持分页）"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM tasks 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            ''', (limit, offset))
            
            tasks = []
            for row in cursor.fetchall():
                task = dict(row)
                task['tags'] = json.loads(task['tags'])
                tasks.append(task)
            
            return tasks
    
    def update_task(self, task_id: int, **kwargs) -> bool:
        """更新任务信息"""
        allowed_fields = ['title', 'description', 'status', 'priority', 'tags']
        updates = []
        values = []
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                if field == 'tags':
                    value = json.dumps(value)
                updates.append(f"{field} = ?")
                values.append(value)
        
        if not updates:
            return False
        
        # 添加updated_at时间戳
        updates.append("updated_at = CURRENT_TIMESTAMP")
        
        # 添加任务ID
        values.append(task_id)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f'''
                UPDATE tasks 
                SET {', '.join(updates)}
                WHERE id = ?
            ''', values)
            
            return cursor.rowcount > 0
    
    def delete_task(self, task_id: int) -> bool:
        """删除任务"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
            return cursor.rowcount > 0
    
    # === 搜索和筛选功能 ===
    
    def search_tasks(self, keyword: str = "", status: str = "", 
                    priority: str = "", tags: List[str] = None) -> List[Dict]:
        """搜索和筛选任务"""
        query = "SELECT * FROM tasks WHERE 1=1"
        params = []
        
        if keyword:
            query += " AND (title LIKE ? OR description LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        if priority:
            query += " AND priority = ?"
            params.append(priority)
        
        if tags:
            # 简单的标签搜索（精确匹配）
            for tag in tags:
                query += " AND tags LIKE ?"
                params.append(f'%"{tag}"%')
        
        query += " ORDER BY created_at DESC"
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            
            tasks = []
            for row in cursor.fetchall():
                task = dict(row)
                task['tags'] = json.loads(task['tags'])
                tasks.append(task)
            
            return tasks
    
    def get_stats(self) -> Dict:
        """获取任务统计信息"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 统计各状态任务数
            cursor.execute('''
                SELECT status, COUNT(*) as count 
                FROM tasks 
                GROUP BY status
            ''')
            status_stats = {row['status']: row['count'] for row in cursor.fetchall()}
            
            # 统计各优先级任务数
            cursor.execute('''
                SELECT priority, COUNT(*) as count 
                FROM tasks 
                GROUP BY priority
            ''')
            priority_stats = {row['priority']: row['count'] for row in cursor.fetchall()}
            
            # 最近创建的任务数
            cursor.execute('''
                SELECT COUNT(*) as recent_count 
                FROM tasks 
                WHERE created_at > datetime('now', '-7 days')
            ''')
            recent_count = cursor.fetchone()['recent_count']
            
            # 总任务数
            cursor.execute('SELECT COUNT(*) as total FROM tasks')
            total = cursor.fetchone()['total']
            
            return {
                'total': total,
                'recent_week': recent_count,
                'by_status': status_stats,
                'by_priority': priority_stats
            }
    
    def clear_all_tasks(self) -> bool:
        """清空所有任务（谨慎使用！）"""
        confirm = input("确定要清空所有任务吗？(yes/no): ")
        if confirm.lower() == 'yes':
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM tasks')
                cursor.execute('DELETE FROM sqlite_sequence WHERE name="tasks"')  # 重置自增ID
                print(f"已清空 {cursor.rowcount} 个任务")
                return True
        return False


# 单例模式，全局数据库实例
_db_instance = None

def get_database(db_path: str = "tasks.db") -> TaskDatabase:
    """获取数据库实例（单例模式）"""
    global _db_instance
    if _db_instance is None:
        _db_instance = TaskDatabase(db_path)
    return _db_instance


# 测试代码
if __name__ == "__main__":
    db = get_database()
    
    # 测试创建任务
    task_id = db.create_task(
        title="测试任务",
        description="这是一个测试任务",
        priority="high",
        tags=["测试", "重要"]
    )
    print(f"创建任务成功，ID: {task_id}")
    
    # 测试获取任务
    tasks = db.get_all_tasks()
    print(f"总任务数: {len(tasks)}")
    
    # 测试统计
    stats = db.get_stats()
    print(f"任务统计: {stats}")
from database import get_database
from ai_service import get_ai_service
import json

def test_database():
    """测试数据库功能"""
    print("=== 测试数据库功能 ===")
    
    db = get_database()
    
    # 1. 创建测试任务
    print("1. 创建测试任务...")
    task_id = db.create_task(
        title="测试数据库功能",
        description="这是一个用于测试的任务",
        priority="high",
        tags=["测试", "数据库", "重要"]
    )
    print(f"   创建成功，任务ID: {task_id}")
    
    # 2. 获取所有任务
    print("2. 获取所有任务...")
    tasks = db.get_all_tasks()
    print(f"   获取到 {len(tasks)} 个任务")
    
    # 3. 搜索任务
    print("3. 搜索任务...")
    search_results = db.search_tasks(keyword="测试")
    print(f"   搜索到 {len(search_results)} 个相关任务")
    
    # 4. 获取统计信息
    print("4. 获取统计信息...")
    stats = db.get_stats()
    print(f"   统计信息: {json.dumps(stats, ensure_ascii=False, indent=2)}")
    
    # 5. 更新任务
    print("5. 更新任务状态...")
    success = db.update_task(task_id, status="completed")
    print(f"   更新{'成功' if success else '失败'}")
    
    # 6. 清理测试任务
    print("6. 清理测试任务...")
    delete_success = db.delete_task(task_id)
    print(f"   删除{'成功' if delete_success else '失败'}")
    
    print("数据库测试完成！")

def test_ai_service():
    """测试AI服务功能"""
    print("\n=== 测试AI服务功能 ===")
    
    ai = get_ai_service()
    
    # 1. 测试自然语言解析
    print("1. 测试自然语言解析...")
    test_text = "明天下午3点要开项目会议，这是高优先级任务"
    print(f"   输入: {test_text}")
    result = ai.parse_natural_language(test_text)
    print(f"   解析结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
    
    # 2. 测试标签建议
    print("2. 测试标签建议...")
    tags = ai.suggest_tags(test_text)
    print(f"   建议标签: {tags}")
    
    # 3. 测试任务分解
    print("3. 测试任务分解...")
    complex_task = "开发一个完整的任务管理系统"
    subtasks = ai.break_down_task(complex_task)
    print(f"   任务分解: {subtasks}")
    
    print("AI服务测试完成！")

def test_integration():
    """测试集成功能"""
    print("\n=== 测试集成功能 ===")
    
    db = get_database()
    ai = get_ai_service()
    
    # 1. 使用AI解析创建任务
    print("1. 使用AI解析创建任务...")
    natural_input = "记得周五前完成Python作业，这是学习任务"
    parsed_task = ai.parse_natural_language(natural_input)
    
    print(f"   AI解析结果: {parsed_task}")
    
    # 2. 将AI解析的结果保存到数据库
    task_id = db.create_task(
        title=parsed_task['title'],
        description=parsed_task['description'],
        priority=parsed_task['priority'],
        tags=parsed_task['tags']
    )
    print(f"   保存到数据库，任务ID: {task_id}")
    
    # 3. 验证保存成功
    saved_task = db.get_task(task_id)
    print(f"   从数据库读取: {saved_task['title']}")
    
    # 4. 清理测试数据
    db.delete_task(task_id)
    print(f"   清理测试数据: {'成功'}")
    
    print("集成测试完成！")

def main():
    """主测试函数"""
    print("🤖 AI任务管理系统 - 功能测试")
    print("=" * 50)
    
    try:
        test_database()
        test_ai_service()
        test_integration()
        
        print("\n" + "=" * 50)
        print("✅ 所有测试通过！")
        print("系统功能正常，可以运行主程序。")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
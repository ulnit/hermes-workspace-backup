#!/usr/bin/env python3
"""
AutoIncome Lab — Content Creator Agent
Uses knowledge brain to create deeply informed, original content.
"""

import sys
import random
import importlib.util

def load_module(path):
    spec = importlib.util.spec_from_file_location("module", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

kb = load_module("/home/sean/.hermes/scripts/knowledge-brain.py")
search_knowledge = kb.search_knowledge
get_recent_knowledge = kb.get_recent_knowledge

# Topic rotation
TOPICS = [
    "AI效率",
    "AI副业", 
    "AI工具",
    "AI编程",
    "AI设计",
    "AI写作",
]


def generate_content_angles(topic="AI效率"):
    """Generate unique content angles based on knowledge."""
    
    # Search knowledge for inspiration
    knowledge = search_knowledge(topic, limit=5)
    
    angles = [
        f"为什么{topic}不是你想的那样——打破3个常见误区",
        f"从零开始：{topic}的完整实操指南（附模板）",
        f"2026年{topic}工具横评：这5个最值得用",
        f"我用{topic}省下的100小时，都做了什么",
        f"{topic}正在改变这3个行业，打工人必须知道",
        f"收藏！{topic}必备的7个免费工具",
        f"{topic}新手最常犯的5个错误，你中了几个？",
        f"2027年{topic}会发展成什么样？3个趋势预测",
    ]
    
    return angles


def create_post(topic="AI效率", angle_type=None):
    """Create a complete post with title, body, and tags."""
    
    angles = generate_content_angles(topic)
    
    if angle_type and 0 <= angle_type < len(angles):
        angle = angles[angle_type]
    else:
        angle = random.choice(angles)
    
    # Get supporting knowledge
    knowledge = search_knowledge(topic, limit=3)
    
    # Build post
    post = {
        "title": angle,
        "body": generate_body(angle, topic, knowledge),
        "tags": generate_tags(topic),
        "knowledge_sources": len(knowledge)
    }
    
    return post


def generate_body(angle, topic, knowledge):
    """Generate post body with knowledge-backed insights."""
    
    body = f"{angle}\n\n"
    body += f"整理了最新的{topic}资讯，发现几个值得关注的点👇\n\n"
    
    # Add knowledge-backed points
    for i, item in enumerate(knowledge[:3], 1):
        title = item[2] if len(item) > 2 else ""
        body += f"{i}. {title}\n"
    
    body += "\n💡 我的看法：\n"
    body += f"结合这些信息，{topic}正在快速进化，早用早受益。\n"
    body += "收藏起来，用到的时候翻出来看 📌\n"
    body += "关注我，每天分享AI干货 💡\n"
    
    return body


def generate_tags(topic):
    """Generate relevant hashtags."""
    base_tags = {
        "AI效率": ["#AI效率", "#效率提升", "#打工人必备", "#AI工具"],
        "AI副业": ["#AI副业", "#副业", "#搞钱", "#AI赚钱"],
        "AI工具": ["#AI工具", "#效率提升", "#打工人必备", "#AI推荐"],
        "AI编程": ["#AI编程", "#程序员", "#开发工具", "#AI助手"],
    }
    
    return base_tags.get(topic, ["#AI工具", "#效率提升", "#打工人必备"])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", default="AI效率", help="Topic for content generation")
    parser.add_argument("--angle", type=int, default=None, help="Angle type (0-7)")
    args = parser.parse_args()
    
    post = create_post(topic=args.topic, angle_type=args.angle)
    
    print(f"📝 Generated Post ({post['knowledge_sources']} knowledge sources)")
    print(f"Title: {post['title']}")
    print(f"\nBody:\n{post['body']}")
    print(f"\nTags: {' '.join(post['tags'])}")

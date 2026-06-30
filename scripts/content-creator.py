#!/usr/bin/env python3
"""
AutoIncome Lab — Content Creator Agent
Uses knowledge brain to create deeply informed, original content.
Steps:
  1. Search knowledge base for relevant info
  2. Analyze trends and gaps
  3. Generate unique angle
  4. Craft compelling content
"""

import sys
import random
sys.path.insert(0, '/home/sean/.hermes/scripts')
from knowledge_brain import search_knowledge, get_recent_knowledge, init_db


def analyze_trends():
    """Analyze what's trending in knowledge base."""
    init_db()
    
    # Get recent AI tool mentions
    recent = get_recent_knowledge(category="AI_News", days=7, limit=20)
    
    # Extract common themes
    themes = {}
    for item in recent:
        content = item[3] if len(item) > 3 else ""
        words = content.lower().split()
        for word in words:
            if len(word) > 3 and word not in ["ai", "tool", "tools", "using", "new", "latest"]:
                themes[word] = themes.get(word, 0) + 1
    
    top_themes = sorted(themes.items(), key=lambda x: x[1], reverse=True)[:10]
    return top_themes


def generate_content_angles(topic="AI效率"):
    """Generate unique content angles based on knowledge."""
    
    # Search knowledge for inspiration
    knowledge = search_knowledge(topic, limit=5)
    
    angles = []
    
    # Angle 1: Contrarian take
    angles.append(f"为什么{topic}不是你想的那样——打破3个常见误区")
    
    # Angle 2: Step-by-step tutorial
    angles.append(f"从零开始：{topic}的完整实操指南（附模板）")
    
    # Angle 3: Comparison
    angles.append(f"2026年{topic}工具横评：这5个最值得用")
    
    # Angle 4: Personal story
    angles.append(f"我用{topic}省下的100小时，都做了什么")
    
    # Angle 5: Industry insight
    angles.append(f"{topic}正在改变这3个行业，打工人必须知道")
    
    # Angle 6: Tool roundup
    angles.append(f"收藏！{topic}必备的7个免费工具")
    
    # Angle 7: Mistakes to avoid
    angles.append(f"{topic}新手最常犯的5个错误，你中了几个？")
    
    # Angle 8: Future prediction
    angles.append(f"2027年{topic}会发展成什么样？3个趋势预测")
    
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
    
    # Add knowledge-backed points (use actual knowledge if available)
    if knowledge and len(knowledge) > 0:
        for i, item in enumerate(knowledge[:3], 1):
            title = item[2] if len(item) > 2 else ""
            content = item[3] if len(item) > 3 else ""
            # Translate/summarize the knowledge point
            body += f"{i}. {title[:50]}\n"
            if content:
                body += f"   {content[:100]}...\n"
    else:
        # Fallback to generic points
        body += "1. 最新AI技术正在快速迭代\n"
        body += "2. 工具门槛越来越低，普通人也能上手\n"
        body += "3. 效率提升是核心痛点\n"
    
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

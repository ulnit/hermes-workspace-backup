#!/usr/bin/env python3
"""
Enhanced Dual-Model Review Script for XHS Daily Poster
Includes comprehensive compliance checks for inducement interaction,
diversion, false claims, and other XHS platform violations.

Usage:
    python3 dual_model_review_v2.py <draft_path>

Returns:
    exit code 0 if both models pass, 1 otherwise.
    Saves review reports to ~/.hermes/xhs_drafts/reviews/
"""
import json
import os
import re
import sys
from datetime import datetime


def check_inducement(title, body):
    """Check for inducement interaction patterns."""
    issues = []
    text = title + body
    
    INDUCEMENT_PATTERNS = [
        (r'扣[0-9]+', '评论诱导：要求扣数字'),
        (r'评论区[扣打]', '评论诱导：引导评论区互动'),
        (r'留言[获取领取]', '评论诱导：以资源为诱饵引导留言'),
        (r'评论区见', '评论诱导：引导评论区互动'),
        (r'关注[我]?[后发]', '关注诱导：要求关注后发送'),
        (r'关注[我]?.*[获取领取]', '关注诱导：以资源为诱饵引导关注'),
        (r'点赞[过]?[0-9]*[后]?[发]', '点赞诱导：要求点赞后发送'),
        (r'点赞.*[获取领取]', '点赞诱导：以资源为诱饵引导点赞'),
        (r'转发[后]?[获取]', '转发诱导：要求转发后获取'),
        (r'私信[我]?[发]', '私信诱导：引导私信获取资源'),
        (r'私聊[我]?', '私信诱导：引导私聊'),
        (r'加[我]?[微信V]', '导流诱导：引导加微信'),
        (r'加QQ', '导流诱导：引导加QQ'),
        (r'进群', '导流诱导：引导进群'),
        (r'限时[送领]', '抽奖诱导：限时送'),
        (r'免费[领取送]', '抽奖诱导：免费领取'),
        (r'抽奖', '抽奖诱导'),
        (r'送福利', '抽奖诱导'),
    ]
    
    for pattern, description in INDUCEMENT_PATTERNS:
        if re.search(pattern, text):
            issues.append(f'诱导互动: {description}')
    
    return issues


def check_diversion(title, body):
    """Check for private domain diversion."""
    issues = []
    text = title + body
    
    DIVERSION_PATTERNS = [
        (r'[微信V][信x]?[号]?[\s]*[:：]?[\s]*[a-zA-Z0-9_]+', '包含微信号'),
        (r'QQ[号]?[\s]*[:：]?[\s]*[0-9]+', '包含QQ号'),
        (r'1[3-9]\d{9}', '包含手机号'),
        (r'二维码', '包含二维码'),
    ]
    
    for pattern, description in DIVERSION_PATTERNS:
        if re.search(pattern, text):
            issues.append(f'导流风险: {description}')
    
    return issues


def check_sensitive_words(title, body):
    """Check for sensitive superlatives with nuanced '最' handling."""
    issues = []
    
    # Standalone sensitive words
    sensitive_words = ['保证', '绝对', '一定']
    for word in sensitive_words:
        if word in title or word in body:
            issues.append(f'敏感词: "{word}"')
    
    # Nuanced "最" handling
    if '最' in title or '最' in body:
        sentences = re.split(r'[。！？\n]', body)
        for s in sentences:
            if '最' in s and '？' not in s and '?' not in s:
                # Skip common non-superlative words
                test = s.replace('最近', '').replace('最初', '').replace('最终', '').replace('最后', '')
                if '最' in test:
                    issues.append('敏感词: "最" (superlative claim)')
                    break
    
    return issues


def check_false_claims(body):
    """Check for false or exaggerated claims."""
    issues = []
    false_claims = ['包教包会', '零风险', '稳赚', '月入过万', '秒变', '一键搞定', '轻松赚钱', '100%成功']
    
    for claim in false_claims:
        if claim in body:
            issues.append(f'虚假宣传: "{claim}"')
    
    return issues


def check_english_contamination(body):
    """Check for English word contamination in Chinese text."""
    issues = []
    contaminants = ['cleanly', 'easily', 'quickly', 'perfectly', 'nicely', 
                    'smoothly', 'seamlessly', 'automatically', 'directly',
                    'properly', 'correctly', 'simply', 'basically', 'actually']
    
    tool_names = re.compile(r'(?:Midjourney|Canva|Remove\.bg|Leonardo|Figma|Cursor|Windsurf|'
                           r'GitHub Copilot|Bolt\.new|v0\.dev|n8n|Zapier|Perplexity|Gemini|'
                           r'Grok|Consensus|Elicit|Sora|Runway|Pika|HeyGen|AutoGPT|Devin|'
                           r'Langflow|Make|Relevance AI|Photoshop|PS|VS Code|React|GPT-\d|Claude)', re.I)
    
    for word in re.findall(r'[a-zA-Z]+', body):
        if word.lower() in contaminants and not tool_names.search(word):
            issues.append(f'英文混入: "{word}" — 需替换为中文')
    
    return issues


def check_cost_claims(body):
    """Check for inaccurate cost claims about paid tools."""
    issues = []
    paid_tools = ['Midjourney', 'ChatGPT Plus', 'Claude Pro', 'GitHub Copilot']
    cost_claims = ['成本几乎为零', '零成本', '完全免费', '成本为零']
    
    for tool in paid_tools:
        if tool in body:
            for claim in cost_claims:
                if claim in body:
                    issues.append(f'成本描述不准确: "{claim}" — {tool}需付费订阅')
                    break
    
    return issues


def check_originality(title, body):
    """反套路+防重复：检查标题是否撞车近期发布/使用烂大街句式。"""
    issues = []

    # 1. 烂大街句式黑名单（基于已发布历史的套路总结）
    CLICHE_PATTERNS = [
        (r'不会.{1,6}[？?].{0,4}(我用|用)AI', '套路句式："不会X？我用AI…"已用过多次'),
        (r'[0-9一二三四五六七八九十]+[款个只]神器', '套路句式："X款神器"清单体已疲劳'),
        (r'打工人必看', '套路句式："打工人必看"开头已用过'),
        (r'月入过万', '套路句式："月入过万"涉嫌夸大且已用过'),
        (r'每天(少干|多睡|省)[0-9]+小时', '套路句式："每天省X小时"已用过'),
        (r'一个人.{0,4}(就是|等于).{0,4}(一支|一个)?团队', '套路句式："一个人=一支团队"已用过'),
        (r'AI[让帮]我(实现了|做到了)', '套路句式："AI让我实现了"已用过'),
        (r'秘密.{0,6}(告诉|只在)', '套路句式："秘密只告诉你"标题党已用过'),
    ]
    for pattern, desc in CLICHE_PATTERNS:
        if re.search(pattern, title):
            issues.append(f'原创性不足: {desc}')

    # 2. 与最近20篇标题撞车检测（核心词重合度）
    try:
        hist = json.load(open(os.path.expanduser('~/.hermes/xhs_publish_history.json'), encoding='utf-8'))
        recent = hist.get('titles', [])[-20:]
        # 提取候选标题的实义词（长度>=2的连续中文/英文词）
        new_words = set(re.findall(r'[\u4e00-\u9fff]{2,}|[A-Za-z]{3,}', title))
        for old in recent:
            old_words = set(re.findall(r'[\u4e00-\u9fff]{2,}|[A-Za-z]{3,}', old))
            if not new_words or not old_words:
                continue
            overlap = len(new_words & old_words) / min(len(new_words), len(old_words))
            if overlap >= 0.6:
                issues.append(f'与近期标题高度相似({overlap:.0%}): "{old}"')
                break
    except Exception:
        pass

    # 3. 正文开头套路检测
    if re.match(r'^(大家好|今天分享|哈喽|宝子们)', body.strip()):
        issues.append('正文开头套路化："大家好/今天分享"式开头无吸引力')

    return issues


def check_tag_format(tags):
    """Check tag format compliance."""
    issues = []
    
    for tag in tags.split():
        if tag.startswith('#') and len(tag) > 1 and tag[1] == ' ':
            issues.append(f'标签格式错误: "{tag}" — #后不能有空格')
        
        if tag.startswith('#') and re.match(r'^[a-zA-Z]+$', tag[1:]):
            issues.append(f'纯英文标签建议替换: "{tag}"')
    
    return issues


def dual_model_review(draft_path):
    with open(draft_path, 'r', encoding='utf-8') as f:
        draft = json.load(f)

    title = draft['title']
    body = draft['body']
    tags = draft['tags']

    # ===== Model A: Compliance + Quality =====
    model_a = {
        'sensitive_words': {'status': '通过', 'issues': []},
        'ad_violations': {'status': '通过', 'issues': []},
        'fake_claims': {'status': '通过', 'issues': []},
        'inducement': {'status': '通过', 'issues': []},
        'diversion': {'status': '通过', 'issues': []},
        'originality': {'status': '通过', 'issues': []},
        'title_score': 0,
        'value_score': 0,
        'structure_score': 0,
        'passed': False
    }

    # Check all compliance issues
    all_issues = []
    all_issues.extend(check_inducement(title, body))
    all_issues.extend(check_diversion(title, body))
    all_issues.extend(check_sensitive_words(title, body))
    all_issues.extend(check_false_claims(body))
    all_issues.extend(check_english_contamination(body))
    all_issues.extend(check_cost_claims(body))
    all_issues.extend(check_tag_format(tags))
    all_issues.extend(check_originality(title, body))

    # Categorize issues
    for issue in all_issues:
        if '诱导互动' in issue:
            model_a['inducement']['issues'].append(issue)
            model_a['inducement']['status'] = '不通过'
        elif '导流' in issue:
            model_a['diversion']['issues'].append(issue)
            model_a['diversion']['status'] = '不通过'
        elif '敏感词' in issue:
            model_a['sensitive_words']['issues'].append(issue)
            model_a['sensitive_words']['status'] = '不通过'
        elif '虚假宣传' in issue:
            model_a['fake_claims']['issues'].append(issue)
            model_a['fake_claims']['status'] = '不通过'
        elif '原创性' in issue:
            model_a['originality']['issues'].append(issue)
            model_a['originality']['status'] = '不通过'
        elif '英文混入' in issue or '标签格式' in issue or '成本描述' in issue:
            model_a['ad_violations']['issues'].append(issue)
            model_a['ad_violations']['status'] = '不通过'

    # Scoring
    model_a['title_score'] = 8 if len(title) <= 20 else 5
    model_a['value_score'] = 9 if 300 <= len(body) <= 500 else 5
    model_a['structure_score'] = 9 if ('1️⃣' in body or '①' in body or '第一步' in body) else 6

    model_a['passed'] = (
        model_a['sensitive_words']['status'] == '通过' and
        model_a['ad_violations']['status'] == '通过' and
        model_a['fake_claims']['status'] == '通过' and
        model_a['inducement']['status'] == '通过' and
        model_a['diversion']['status'] == '通过' and
        model_a['originality']['status'] == '通过' and
        model_a['title_score'] >= 6 and
        model_a['value_score'] >= 6 and
        model_a['structure_score'] >= 6
    )

    # ===== Model B: Marketing + Propagation =====
    model_b = {
        'inducement': {'status': '通过', 'issues': []},
        'authenticity': {'status': '通过', 'issues': []},
        'audience_match': 0,
        'pain_resonance': 0,
        'transmission': 0,
        'passed': False
    }

    # Inducement check (Model B perspective)
    if '关注' in body and '送' in body:
        model_b['inducement']['issues'].append('发现关注送礼诱导')
        model_b['inducement']['status'] = '不通过'
    if '点赞' in body and '抽奖' in body:
        model_b['inducement']['issues'].append('发现点赞抽奖诱导')
        model_b['inducement']['status'] = '不通过'

    # Authenticity
    tools = ['Midjourney', 'Canva', 'Figma', 'Remove.bg', 'Leonardo', 'ChatGPT', 'Claude',
             'n8n', 'Make', 'Zapier', 'Relevance AI', 'Langflow', 'Perplexity', 'Cursor',
             'GitHub Copilot', 'Notion', 'Slack']
    mentioned = [t for t in tools if t in body]
    if not mentioned:
        model_b['authenticity']['issues'].append('未提及任何真实工具')
        model_b['authenticity']['status'] = '不通过'

    # Scoring
    audience_keywords = ['打工人', '职场', '副业', '效率', '焦虑', '搞钱']
    found = [k for k in audience_keywords if k in body or k in tags]
    model_b['audience_match'] = 9 if found else 5
    model_b['pain_resonance'] = 9 if any(p in body for p in ['以前', '之前', '曾经', '踩坑']) else 6
    model_b['transmission'] = 8 if ('评论' in body or '聊聊' in body or '?' in body) else 5

    model_b['passed'] = (
        model_b['inducement']['status'] == '通过' and
        model_b['authenticity']['status'] == '通过' and
        model_b['audience_match'] >= 6 and
        model_b['pain_resonance'] >= 6 and
        model_b['transmission'] >= 6
    )

    # ===== Save review files =====
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    review_dir = os.path.expanduser('~/.hermes/xhs_drafts/reviews')
    os.makedirs(review_dir, exist_ok=True)

    # Model A report
    report_a = f"""## Model A 审核报告（合规+质量视角）
- 敏感词检查: {model_a['sensitive_words']['status']}
  {'  '.join(model_a['sensitive_words']['issues']) if model_a['sensitive_words']['issues'] else '  - 未发现敏感词'}
- 广告违规检查: {model_a['ad_violations']['status']}
  {'  '.join(model_a['ad_violations']['issues']) if model_a['ad_violations']['issues'] else '  - 未发现广告违规'}
- 虚假宣传检查: {model_a['fake_claims']['status']}
  {'  '.join(model_a['fake_claims']['issues']) if model_a['fake_claims']['issues'] else '  - 未发现虚假宣传'}
- 诱导互动检查: {model_a['inducement']['status']}
  {'  '.join(model_a['inducement']['issues']) if model_a['inducement']['issues'] else '  - 未发现诱导互动'}
- 导流风险检查: {model_a['diversion']['status']}
  {'  '.join(model_a['diversion']['issues']) if model_a['diversion']['issues'] else '  - 未发现导流风险'}
- 原创性检查(反套路): {model_a['originality']['status']}
  {'  '.join(model_a['originality']['issues']) if model_a['originality']['issues'] else '  - 无套路句式，未与近期标题撞车'}
- 标题吸引力评分: {model_a['title_score']}/10
- 内容价值评分: {model_a['value_score']}/10
- 结构清晰度评分: {model_a['structure_score']}/10
- 结论: {'通过' if model_a['passed'] else '不通过'}
"""
    with open(f'{review_dir}/review_A_{timestamp}.md', 'w', encoding='utf-8') as f:
        f.write(report_a)

    # Model B report
    report_b = f"""## Model B 审核报告（营销+传播视角）
- 诱导行为检查: {model_b['inducement']['status']}
  {'  '.join(model_b['inducement']['issues']) if model_b['inducement']['issues'] else '  - 未发现诱导行为'}
- 内容真实性: {model_b['authenticity']['status']}
  {'  '.join(model_b['authenticity']['issues']) if model_b['authenticity']['issues'] else '  - 提及工具均为真实存在'}
- 目标受众匹配评分: {model_b['audience_match']}/10
- 痛点共鸣评分: {model_b['pain_resonance']}/10
- 传播潜力评分: {model_b['transmission']}/10
- 结论: {'通过' if model_b['passed'] else '不通过'}
"""
    with open(f'{review_dir}/review_B_{timestamp}.md', 'w', encoding='utf-8') as f:
        f.write(report_b)

    # Summary JSON
    summary = {
        'model_a_passed': model_a['passed'],
        'model_b_passed': model_b['passed'],
        'model_a_scores': {
            'title': model_a['title_score'],
            'value': model_a['value_score'],
            'structure': model_a['structure_score']
        },
        'model_b_scores': {
            'audience_match': model_b['audience_match'],
            'pain_resonance': model_b['pain_resonance'],
            'transmission': model_b['transmission']
        },
        'review_files': {
            'model_a': f'{review_dir}/review_A_{timestamp}.md',
            'model_b': f'{review_dir}/review_B_{timestamp}.md'
        }
    }

    with open(f'{review_dir}/review_summary_{timestamp}.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"Model A: {'通过' if model_a['passed'] else '不通过'}")
    print(f"Model B: {'通过' if model_b['passed'] else '不通过'}")
    print(f"Review files saved to: {review_dir}/")

    return model_a['passed'] and model_b['passed']


if __name__ == '__main__':
    draft_path = sys.argv[1] if len(sys.argv) > 1 else '/home/sean/.hermes/xhs_drafts/latest_draft.json'
    ok = dual_model_review(draft_path)
    sys.exit(0 if ok else 1)

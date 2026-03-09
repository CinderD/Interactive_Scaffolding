#!/usr/bin/env python3
"""
分析8个参与者的quiz成绩与interactive scaffolding功能的关系
"""

import json
import os
from pathlib import Path
from collections import defaultdict
import pandas as pd

# 定义4种counterbalance设置
COUNTERBALANCE_DEF = {
    1: {"name": "Mode 1", "sequence": ["A_interactive", "C_regular"]},
    2: {"name": "Mode 2", "sequence": ["C_interactive", "A_regular"]},
    3: {"name": "Mode 3", "sequence": ["A_regular", "C_interactive"]},
    4: {"name": "Mode 4", "sequence": ["C_regular", "A_interactive"]},
}

# 参与者映射
PARTICIPANTS = {
    "01_zhongyu": 1,
    "02_youkang": 1,
    "03_meiyu": 2,
    "04_yuhang": 2,
    "05_yihao": 3,
    "06_cenzi": 3,
    "07_yuzhuo": 4,
    "08_longfei": 4,
}

def parse_session_dir(session_dir):
    """解析单个session目录，提取participant信息"""
    parts = session_dir.name.split("_")
    if len(parts) >= 3 and parts[0].startswith("0"):
        participant_id = f"{parts[0]}_{parts[1]}"
        mode = int(parts[3]) if parts[2] == "mode" else None
        return participant_id, mode
    return None, None

def load_quiz_data(session_path):
    """加载quiz提交数据"""
    quiz_file = session_path / "quiz_submissions.jsonl"
    if not quiz_file.exists():
        return []
    
    quizzes = []
    with open(quiz_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                quizzes.append(json.loads(line))
    return quizzes

def load_dialogue_data(session_path):
    """加载对话数据，分析scaffolding使用情况"""
    dialogue_file = session_path / "dialogue_turns.jsonl"
    if not dialogue_file.exists():
        return []
    
    dialogues = []
    with open(dialogue_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                dialogues.append(json.loads(line))
    return dialogues

def analyze_scaffolding_usage(dialogues, condition_id):
    """分析特定条件下的scaffolding使用情况"""
    condition_dialogues = [d for d in dialogues if d.get('conditionId') == condition_id]
    
    if not condition_dialogues:
        return {
            'total_turns': 0,
            'turns_with_scaffolding': 0,
            'scaffolding_rate': 0.0,
            'scaffold_types': defaultdict(int),
            'scaffold_intents': defaultdict(int),
        }
    
    turns_with_scaffolding = 0
    scaffold_types = defaultdict(int)
    scaffold_intents = defaultdict(int)
    
    for turn in condition_dialogues:
        llm_response = turn.get('llmResponse', {})
        if llm_response.get('usesScaffolding'):
            turns_with_scaffolding += 1
            scaffold_type = llm_response.get('scaffoldType')
            scaffold_intent = llm_response.get('scaffoldIntent')
            if scaffold_type:
                scaffold_types[scaffold_type] += 1
            if scaffold_intent:
                scaffold_intents[scaffold_intent] += 1
    
    return {
        'total_turns': len(condition_dialogues),
        'turns_with_scaffolding': turns_with_scaffolding,
        'scaffolding_rate': turns_with_scaffolding / len(condition_dialogues) if condition_dialogues else 0.0,
        'scaffold_types': dict(scaffold_types),
        'scaffold_intents': dict(scaffold_intents),
    }

def main():
    sessions_dir = Path("logs/sessions")
    
    results = []
    
    # 遍历所有session目录
    for session_dir in sessions_dir.iterdir():
        if not session_dir.is_dir():
            continue
        
        participant_id, mode = parse_session_dir(session_dir)
        if not participant_id or not mode:
            continue
        
        # 加载数据
        quizzes = load_quiz_data(session_dir)
        dialogues = load_dialogue_data(session_dir)
        
        # 分析每个phase的数据
        for quiz in quizzes:
            condition_id = quiz.get('conditionId')
            phase_index = quiz.get('phaseIndex')
            is_interactive = quiz.get('interactive', False)
            score = quiz.get('score', 0)
            total = quiz.get('totalQuestions', 10)
            proof_id = quiz.get('proofId')
            
            # 分析该condition下的scaffolding使用
            scaffolding_stats = analyze_scaffolding_usage(dialogues, condition_id)
            
            results.append({
                'participant_id': participant_id,
                'participant_name': participant_id.split('_')[1],
                'mode': mode,
                'mode_name': COUNTERBALANCE_DEF[mode]['name'],
                'phase_index': phase_index,
                'proof_id': proof_id,
                'condition_id': condition_id,
                'interactive': is_interactive,
                'score': score,
                'total_questions': total,
                'score_percentage': (score / total * 100) if total > 0 else 0,
                'total_turns': scaffolding_stats['total_turns'],
                'turns_with_scaffolding': scaffolding_stats['turns_with_scaffolding'],
                'scaffolding_rate': scaffolding_stats['scaffolding_rate'],
                'scaffold_types': scaffolding_stats['scaffold_types'],
                'scaffold_intents': scaffolding_stats['scaffold_intents'],
            })
    
    # 转换为DataFrame
    df = pd.DataFrame(results)
    
    # 保存原始数据
    df.to_csv('quiz_scaffolding_analysis.csv', index=False, encoding='utf-8-sig')
    print("✅ 数据已保存到 quiz_scaffolding_analysis.csv")
    
    # 打印摘要统计
    print("\n" + "="*80)
    print("📊 分析摘要")
    print("="*80)
    
    # 按interactive/non-interactive分组统计
    print("\n1. Interactive vs Non-Interactive 成绩对比:")
    interactive_stats = df.groupby('interactive').agg({
        'score': ['mean', 'std', 'count'],
        'score_percentage': ['mean', 'std'],
    }).round(2)
    print(interactive_stats)
    
    # 按mode分组统计
    print("\n2. 各Counterbalance Mode的成绩:")
    mode_stats = df.groupby(['mode', 'mode_name', 'interactive']).agg({
        'score': ['mean', 'std', 'count'],
        'score_percentage': ['mean'],
        'scaffolding_rate': ['mean'],
    }).round(2)
    print(mode_stats)
    
    # Interactive条件下的scaffolding使用情况
    print("\n3. Interactive条件下的Scaffolding使用情况:")
    interactive_df = df[df['interactive'] == True]
    if len(interactive_df) > 0:
        print(f"   平均对话轮数: {interactive_df['total_turns'].mean():.2f}")
        print(f"   平均Scaffolding使用率: {interactive_df['scaffolding_rate'].mean():.2%}")
        print(f"   Scaffolding类型分布:")
        all_types = {}
        for types_dict in interactive_df['scaffold_types']:
            for k, v in types_dict.items():
                all_types[k] = all_types.get(k, 0) + v
        for k, v in sorted(all_types.items(), key=lambda x: x[1], reverse=True):
            print(f"     {k}: {v}")
    
    # 按participant详细展示
    print("\n4. 各参与者详细数据:")
    print("-"*80)
    for participant_id in sorted(df['participant_id'].unique()):
        participant_df = df[df['participant_id'] == participant_id]
        participant_name = participant_df.iloc[0]['participant_name']
        mode = participant_df.iloc[0]['mode']
        mode_name = participant_df.iloc[0]['mode_name']
        
        print(f"\n{participant_id} ({participant_name}, {mode_name}):")
        for _, row in participant_df.iterrows():
            interactive_str = "Interactive" if row['interactive'] else "Non-Interactive"
            print(f"  Phase {row['phase_index']} ({row['condition_id']}, {interactive_str}):")
            print(f"    Quiz成绩: {row['score']}/{row['total_questions']} ({row['score_percentage']:.1f}%)")
            if row['interactive']:
                print(f"    对话轮数: {row['total_turns']}")
                print(f"    Scaffolding使用: {row['turns_with_scaffolding']}/{row['total_turns']} ({row['scaffolding_rate']:.1%})")
                if row['scaffold_types']:
                    print(f"    Scaffolding类型: {row['scaffold_types']}")
    
    # 相关性分析
    print("\n5. 成绩与Scaffolding使用的关系:")
    print("-"*80)
    interactive_df = df[df['interactive'] == True].copy()
    if len(interactive_df) > 0:
        # 计算相关性
        correlation = interactive_df['score_percentage'].corr(interactive_df['scaffolding_rate'])
        print(f"   成绩百分比 vs Scaffolding使用率 相关系数: {correlation:.3f}")
        
        # 按scaffolding使用率分组
        interactive_df['scaffolding_level'] = pd.cut(
            interactive_df['scaffolding_rate'],
            bins=[0, 0.3, 0.7, 1.0],
            labels=['Low (0-30%)', 'Medium (30-70%)', 'High (70-100%)']
        )
        scaffolding_comparison = interactive_df.groupby('scaffolding_level').agg({
            'score_percentage': ['mean', 'std', 'count']
        }).round(2)
        print("\n   不同Scaffolding使用率组的平均成绩:")
        print(scaffolding_comparison)
    
    print("\n" + "="*80)
    print("✅ 分析完成！")
    print("="*80)

if __name__ == "__main__":
    main()






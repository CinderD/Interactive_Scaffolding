#!/usr/bin/env python3
"""
分析成绩与interactive/non-interactive模式下问题数量的关系
"""

import json
import pandas as pd
from pathlib import Path
from collections import defaultdict

def parse_session_dir(session_dir):
    """解析单个session目录，提取participant信息"""
    parts = session_dir.name.split("_")
    if len(parts) >= 4 and parts[0].startswith("0") and parts[2] == "mode":
        participant_id = f"{parts[0]}_{parts[1]}"
        try:
            mode = int(parts[3])
        except (ValueError, IndexError):
            mode = None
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
    """加载对话数据"""
    dialogue_file = session_path / "dialogue_turns.jsonl"
    if not dialogue_file.exists():
        return []
    
    dialogues = []
    with open(dialogue_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                dialogues.append(json.loads(line))
    return dialogues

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
        quizzes = load_quiz_data(session_path=session_dir)
        dialogues = load_dialogue_data(session_path=session_dir)
        
        # 分析每个phase的数据
        for quiz in quizzes:
            condition_id = quiz.get('conditionId')
            phase_index = quiz.get('phaseIndex')
            is_interactive = quiz.get('interactive', False)
            score = quiz.get('score', 0)
            total = quiz.get('totalQuestions', 10)
            proof_id = quiz.get('proofId')
            
            # 统计该condition下的对话轮数（问题数量）
            condition_dialogues = [d for d in dialogues if d.get('conditionId') == condition_id]
            question_count = len(condition_dialogues)  # 用户提问的次数
            
            # 统计scaffolding使用情况
            scaffolding_count = sum(1 for d in condition_dialogues 
                                  if d.get('llmResponse', {}).get('usesScaffolding', False))
            
            results.append({
                'participant_id': participant_id,
                'participant_name': participant_id.split('_')[1],
                'mode': mode,
                'phase_index': phase_index,
                'proof_id': proof_id,
                'condition_id': condition_id,
                'interactive': is_interactive,
                'score': score,
                'total_questions': total,
                'score_percentage': (score / total * 100) if total > 0 else 0,
                'question_count': question_count,  # 对话中的问题数量
                'scaffolding_count': scaffolding_count,
                'scaffolding_rate': scaffolding_count / question_count if question_count > 0 else 0,
            })
    
    # 转换为DataFrame
    df = pd.DataFrame(results)
    
    # 保存数据
    df.to_csv('question_count_analysis.csv', index=False, encoding='utf-8-sig')
    print("✅ 数据已保存到 question_count_analysis.csv")
    
    # 分析报告
    print("\n" + "="*90)
    print("📊 成绩与问题数量关系分析")
    print("="*90)
    
    # 1. Interactive vs Non-Interactive 问题数量对比
    print("\n【1. Interactive vs Non-Interactive 问题数量对比】")
    print("-"*90)
    mode_comparison = df.groupby('interactive').agg({
        'question_count': ['mean', 'std', 'min', 'max', 'count'],
        'score_percentage': ['mean', 'std'],
    }).round(2)
    print(mode_comparison)
    
    # 2. 问题数量与成绩的关系（Interactive条件）
    print("\n【2. Interactive条件下：问题数量与成绩的关系】")
    print("-"*90)
    interactive_df = df[df['interactive'] == True].copy()
    
    if len(interactive_df) > 0:
        # 相关性
        corr = interactive_df['question_count'].corr(interactive_df['score_percentage'])
        print(f"问题数量 vs 成绩 相关系数: {corr:.3f}")
        
        # 按问题数量分组
        interactive_df['question_group'] = pd.cut(
            interactive_df['question_count'],
            bins=[0, 2, 4, 10],
            labels=['少 (≤2)', '中 (3-4)', '多 (≥5)']
        )
        
        question_group_stats = interactive_df.groupby('question_group', observed=True).agg({
            'score_percentage': ['mean', 'std', 'count'],
            'question_count': ['mean'],
        }).round(2)
        print("\n按问题数量分组的成绩:")
        print(question_group_stats)
        
        # 详细数据
        print("\n详细数据:")
        for _, row in interactive_df.sort_values('question_count').iterrows():
            print(f"  {row['participant_name']} ({row['proof_id']}): "
                  f"{row['question_count']}个问题 → {row['score']}/10 ({row['score_percentage']:.1f}%)")
    
    # 3. Non-Interactive条件下的情况
    print("\n【3. Non-Interactive条件下：问题数量与成绩的关系】")
    print("-"*90)
    non_interactive_df = df[df['interactive'] == False].copy()
    
    if len(non_interactive_df) > 0:
        print(f"Non-Interactive条件的问题数量: {non_interactive_df['question_count'].sum()}个")
        print(f"平均成绩: {non_interactive_df['score_percentage'].mean():.2f}%")
        print("\n详细数据:")
        for _, row in non_interactive_df.sort_values('score_percentage', ascending=False).iterrows():
            print(f"  {row['participant_name']} ({row['proof_id']}): "
                  f"{row['question_count']}个问题 → {row['score']}/10 ({row['score_percentage']:.1f}%)")
    
    # 4. 问题数量差异分析
    print("\n【4. 问题数量差异分析】")
    print("-"*90)
    
    # 按participant比较
    participant_stats = []
    for participant_id in df['participant_id'].unique():
        participant_df = df[df['participant_id'] == participant_id]
        interactive_row = participant_df[participant_df['interactive'] == True]
        non_interactive_row = participant_df[participant_df['interactive'] == False]
        
        if len(interactive_row) > 0 and len(non_interactive_row) > 0:
            participant_stats.append({
                'participant_id': participant_id,
                'participant_name': participant_df.iloc[0]['participant_name'],
                'interactive_questions': interactive_row.iloc[0]['question_count'],
                'interactive_score': interactive_row.iloc[0]['score_percentage'],
                'non_interactive_questions': non_interactive_row.iloc[0]['question_count'],
                'non_interactive_score': non_interactive_row.iloc[0]['score_percentage'],
                'question_diff': interactive_row.iloc[0]['question_count'] - non_interactive_row.iloc[0]['question_count'],
                'score_diff': interactive_row.iloc[0]['score_percentage'] - non_interactive_row.iloc[0]['score_percentage'],
            })
    
    stats_df = pd.DataFrame(participant_stats)
    if len(stats_df) > 0:
        print("\n各参与者的问题数量与成绩对比:")
        print(stats_df[['participant_name', 
                       'interactive_questions', 'interactive_score',
                       'non_interactive_questions', 'non_interactive_score',
                       'question_diff', 'score_diff']].to_string(index=False))
        
        print(f"\n平均问题数量差异: {stats_df['question_diff'].mean():.2f}")
        print(f"平均成绩差异: {stats_df['score_diff'].mean():.2f}")
        
        # 相关性
        corr_question_score = stats_df['question_diff'].corr(stats_df['score_diff'])
        print(f"\n问题数量差异 vs 成绩差异 相关系数: {corr_question_score:.3f}")
    
    # 5. Proof A vs Proof C的问题数量对比
    print("\n【5. Proof A vs Proof C的问题数量对比（Interactive条件下）】")
    print("-"*90)
    proof_comparison = interactive_df.groupby('proof_id').agg({
        'question_count': ['mean', 'std', 'count'],
        'score_percentage': ['mean', 'std'],
    }).round(2)
    print(proof_comparison)
    
    print("\n" + "="*90)
    print("✅ 分析完成！")
    print("="*90)

if __name__ == "__main__":
    main()






#!/usr/bin/env python3
"""
详细分析8个参与者的quiz成绩与interactive scaffolding功能的关系
包括scaffolding类型、数量、意图等详细分析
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

def analyze_scaffolding_detailed(dialogues, condition_id):
    """详细分析特定条件下的scaffolding使用情况"""
    condition_dialogues = [d for d in dialogues if d.get('conditionId') == condition_id]
    
    if not condition_dialogues:
        return {
            'total_turns': 0,
            'turns_with_scaffolding': 0,
            'total_scaffolding_instances': 0,
            'scaffolding_rate': 0.0,
            'scaffold_types': defaultdict(int),
            'scaffold_intents': defaultdict(int),
            'masked_words_count': 0,
            'avg_mask_per_turn': 0.0,
        }
    
    turns_with_scaffolding = 0
    total_scaffolding_instances = 0
    scaffold_types = defaultdict(int)
    scaffold_intents = defaultdict(int)
    total_masked_words = 0
    
    for turn in condition_dialogues:
        llm_response = turn.get('llmResponse', {})
        if llm_response.get('usesScaffolding'):
            turns_with_scaffolding += 1
            scaffold_type = llm_response.get('scaffoldType')
            scaffold_intent = llm_response.get('scaffoldIntent')
            masked_words = llm_response.get('maskedWords', [])
            
            if scaffold_type:
                scaffold_types[scaffold_type] += 1
            if scaffold_intent:
                scaffold_intents[scaffold_intent] += 1
            
            total_scaffolding_instances += 1
            total_masked_words += len(masked_words)
    
    return {
        'total_turns': len(condition_dialogues),
        'turns_with_scaffolding': turns_with_scaffolding,
        'total_scaffolding_instances': total_scaffolding_instances,
        'scaffolding_rate': turns_with_scaffolding / len(condition_dialogues) if condition_dialogues else 0.0,
        'scaffold_types': dict(scaffold_types),
        'scaffold_intents': dict(scaffold_intents),
        'masked_words_count': total_masked_words,
        'avg_mask_per_turn': total_masked_words / turns_with_scaffolding if turns_with_scaffolding > 0 else 0.0,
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
            
            # 分析该condition下的scaffolding使用
            scaffolding_stats = analyze_scaffolding_detailed(dialogues, condition_id)
            
            # 提取主要的scaffolding类型和意图
            main_scaffold_type = max(scaffolding_stats['scaffold_types'].items(), key=lambda x: x[1])[0] if scaffolding_stats['scaffold_types'] else None
            main_scaffold_intent = max(scaffolding_stats['scaffold_intents'].items(), key=lambda x: x[1])[0] if scaffolding_stats['scaffold_intents'] else None
            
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
                'total_scaffolding_instances': scaffolding_stats['total_scaffolding_instances'],
                'scaffolding_rate': scaffolding_stats['scaffolding_rate'],
                'masked_words_count': scaffolding_stats['masked_words_count'],
                'avg_mask_per_turn': scaffolding_stats['avg_mask_per_turn'],
                'main_scaffold_type': main_scaffold_type,
                'main_scaffold_intent': main_scaffold_intent,
                'scaffold_types': str(scaffolding_stats['scaffold_types']),
                'scaffold_intents': str(scaffolding_stats['scaffold_intents']),
            })
    
    # 转换为DataFrame
    df = pd.DataFrame(results)
    
    # 保存详细数据
    df.to_csv('quiz_scaffolding_detailed_analysis.csv', index=False, encoding='utf-8-sig')
    print("✅ 详细数据已保存到 quiz_scaffolding_detailed_analysis.csv")
    
    # 打印分析报告
    print("\n" + "="*90)
    print("📊 Quiz成绩与Interactive Scaffolding关系分析报告")
    print("="*90)
    
    # 1. 总体对比
    print("\n【1. Interactive vs Non-Interactive 总体对比】")
    print("-"*90)
    overall = df.groupby('interactive').agg({
        'score': ['mean', 'std', 'count'],
        'score_percentage': ['mean', 'std'],
    }).round(2)
    print(overall)
    
    interactive_mean = df[df['interactive'] == True]['score_percentage'].mean()
    non_interactive_mean = df[df['interactive'] == False]['score_percentage'].mean()
    improvement = interactive_mean - non_interactive_mean
    print(f"\n平均成绩提升: {improvement:.2f} 百分点")
    
    # 2. 各Counterbalance Mode对比
    print("\n【2. 各Counterbalance Mode的成绩对比】")
    print("-"*90)
    mode_comparison = df.groupby(['mode', 'mode_name', 'interactive']).agg({
        'score_percentage': ['mean', 'std', 'count'],
    }).round(2)
    print(mode_comparison)
    
    # 3. Scaffolding使用详情
    print("\n【3. Interactive条件下的Scaffolding使用详情】")
    print("-"*90)
    interactive_df = df[df['interactive'] == True].copy()
    if len(interactive_df) > 0:
        print(f"平均对话轮数: {interactive_df['total_turns'].mean():.2f} (范围: {interactive_df['total_turns'].min()}-{interactive_df['total_turns'].max()})")
        print(f"平均Scaffolding使用率: {interactive_df['scaffolding_rate'].mean():.1%}")
        print(f"平均每次对话的mask数量: {interactive_df['avg_mask_per_turn'].mean():.2f}")
        print(f"\nScaffolding类型分布:")
        all_types = defaultdict(int)
        for types_str in interactive_df['scaffold_types']:
            if types_str and types_str != '{}':
                # 简单的字符串解析
                for item in types_str.replace('{', '').replace('}', '').split(','):
                    if ':' in item:
                        k, v = item.split(':')
                        k = k.strip().strip("'\"")
                        v = int(v.strip())
                        all_types[k] += v
        for k, v in sorted(all_types.items(), key=lambda x: x[1], reverse=True):
            print(f"  {k}: {v}次 ({v/sum(all_types.values())*100:.1f}%)")
        
        print(f"\nScaffolding意图分布:")
        all_intents = defaultdict(int)
        for intents_str in interactive_df['scaffold_intents']:
            if intents_str and intents_str != '{}':
                for item in intents_str.replace('{', '').replace('}', '').split(','):
                    if ':' in item:
                        k, v = item.split(':')
                        k = k.strip().strip("'\"")
                        v = int(v.strip())
                        all_intents[k] += v
        for k, v in sorted(all_intents.items(), key=lambda x: x[1], reverse=True):
            print(f"  {k}: {v}次 ({v/sum(all_intents.values())*100:.1f}%)")
    
    # 4. 详细参与者数据
    print("\n【4. 各参与者详细数据（包含Scaffolding使用）】")
    print("-"*90)
    for participant_id in sorted(df['participant_id'].unique()):
        participant_df = df[df['participant_id'] == participant_id]
        participant_name = participant_df.iloc[0]['participant_name']
        mode = participant_df.iloc[0]['mode']
        mode_name = participant_df.iloc[0]['mode_name']
        
        print(f"\n{participant_id} ({participant_name}, {mode_name}):")
        for _, row in participant_df.iterrows():
            interactive_str = "✓ Interactive" if row['interactive'] else "  Non-Interactive"
            print(f"  Phase {row['phase_index']} ({row['proof_id']}, {interactive_str}):")
            print(f"    Quiz: {row['score']}/{row['total_questions']} ({row['score_percentage']:.1f}%)")
            if row['interactive']:
                print(f"    对话: {row['total_turns']}轮 | Scaffolding: {row['turns_with_scaffolding']}/{row['total_turns']} ({row['scaffolding_rate']:.1%})")
                print(f"    Mask数量: {row['masked_words_count']} (平均每轮 {row['avg_mask_per_turn']:.1f}个)")
                if row['main_scaffold_type']:
                    print(f"    主要类型: {row['main_scaffold_type']} | 意图: {row['main_scaffold_intent']}")
    
    # 5. 相关性分析
    print("\n【5. 成绩与Scaffolding特征的相关性分析】")
    print("-"*90)
    interactive_df = df[df['interactive'] == True].copy()
    if len(interactive_df) > 0:
        correlations = []
        for col in ['total_turns', 'turns_with_scaffolding', 'masked_words_count', 'avg_mask_per_turn']:
            corr = interactive_df['score_percentage'].corr(interactive_df[col])
            correlations.append((col, corr))
            if not pd.isna(corr):
                print(f"  成绩 vs {col}: {corr:.3f}")
        
        # 按对话轮数分组
        print(f"\n  按对话轮数分组的成绩:")
        interactive_df['turn_group'] = pd.cut(
            interactive_df['total_turns'],
            bins=[0, 3, 5, 10],
            labels=['Low (≤3)', 'Medium (4-5)', 'High (≥6)']
        )
        turn_group_stats = interactive_df.groupby('turn_group', observed=True).agg({
            'score_percentage': ['mean', 'std', 'count']
        }).round(2)
        print(turn_group_stats)
        
        # 按mask数量分组
        print(f"\n  按Mask数量分组的成绩:")
        interactive_df['mask_group'] = pd.cut(
            interactive_df['masked_words_count'],
            bins=[0, 5, 10, 20],
            labels=['Low (≤5)', 'Medium (6-10)', 'High (≥11)']
        )
        mask_group_stats = interactive_df.groupby('mask_group', observed=True).agg({
            'score_percentage': ['mean', 'std', 'count']
        }).round(2)
        print(mask_group_stats)
    
    # 6. Proof A vs Proof C对比
    print("\n【6. Proof A vs Proof C的成绩对比（Interactive条件下）】")
    print("-"*90)
    proof_comparison = interactive_df.groupby('proof_id').agg({
        'score_percentage': ['mean', 'std', 'count'],
        'total_turns': ['mean'],
        'avg_mask_per_turn': ['mean'],
    }).round(2)
    print(proof_comparison)
    
    print("\n" + "="*90)
    print("✅ 分析完成！")
    print("="*90)

if __name__ == "__main__":
    main()


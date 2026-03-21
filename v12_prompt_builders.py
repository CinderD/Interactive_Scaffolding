"""V12 prompt builders for large-scale annotation.

This module intentionally contains *only* pure prompt-construction helpers,
so other scripts can import without side effects.

Prompt versioning
-----------------
In this workspace, the V12 prompt currently corresponds to the repicked-258
prompt sweep variant with the best zixin-vs-LLM agreement.
"""
from __future__ import annotations

# Matches the best-performing prompt variant in the repicked-258 sweep.
PROMPT_VERSION = "v21style_prompt_v5m"


def create_conversation_level_prompt(first_user_utterance: str, full_conversation_text: str) -> str:
    return f"""You are an expert in educational discourse analysis. Analyze the conversation based on the following criteria.

### 1. LEARNING INTENT (Based on FIRST User Utterance)
**Label**: Learning Intent
**Options**: 
- **INTENTIONAL**: User wants to understand information/concepts (e.g., "what is dynamic programming?", "Why does this work?"). 
    - **Includes**: Requests for knowledge organization (e.g., "Give me a table of literature survey", "List the features of Java 8") and methodology inquiries (e.g., "How would you call this function?", "How to use this tool?").
    - **Note**: If the user utterance only includes key words or terms(e.g., javascripts), we consider it as **UNINTENTIONAL** (Keyword Search).
- **UNINTENTIONAL**: Direct task completion without learning focus (e.g., "help me fix my code", "write a function for me"). 
    - **Includes**: Debugging requests, Code generation requests, Keyword searches (e.g., "Bing AI"), and Quizzes/Testing the bot (e.g., "What is the capital of France?" as a test).
    - **Note**: If the user utterance send the whole code snippet and ask the assistant to fix it, we consider it as UNINTENTIONAL.
**Description**: Please annotate the learning intent type of the conversation based on the first user utterance.

### 2. CONVERSATION TOPIC (Based on Full Conversation)
**Label**: Conversation Topic
**Options**: 
- **1**: Coding-related (Broadly defined as Technical/Software/Computing topics)
    - **Includes**: Programming (Python, Java, etc.), Algorithms, Software Engineering (Theory, Requirements, Testing), Data Science/ML (including Data Transformation/ETL), Cloud Infrastructure, Specialized Software Usage (Blender, COMSOL, Postman), Excel Formulas/VBA, Web Design/UI.
- **0**: Non-coding (General topics, non-technical discussions)
    - **Includes**: General writing (emails, essays), General knowledge (history, biology), Daily life chat, Keyword searches (e.g., "Bing AI", "weather") if no technical context follows.
    - **Includes**: General Software/Platform Recommendations (e.g., "Best video editor", "How to use Zoom") unless explicitly about programming APIs/libraries.
    - **Includes**: General AI Assistant queries (e.g., "Bing AI", "Who are you?") without technical follow-up.

### 3. LANGUAGE (Based on Full Conversation)

### 3. LANGUAGE (Based on Full Conversation)
**Label**: Language
**Options**: 
- **1**: The Users' questions or prompts are in English. Note: If the user code is in English, but the users' question or requirement are in other language, we consider it as NOT English.
- **0**: The Users' questions or prompts are Not Primarily in English

---
**First User Utterance**: "{first_user_utterance}"

**Full Conversation Preview**:
{full_conversation_text[:5000]}... (truncated)

---
**Output Format (JSON)**:
{{
  "learning_intent": "INTENTIONAL" | "UNINTENTIONAL",
  "conversation_topic": "1" | "0",
  "language": "1" | "0",
  "reasoning": "brief explanation"
}}
"""


def create_user_turn_prompt(current_utterance: str, context_utterance: str) -> str:
    return f"""You are an expert in educational discourse analysis. Analyze the USER turn based on the following engagement definitions.

**IMPORTANT GUIDELINES**:
1. **Multiple Labels**: A single utterance CAN have multiple labels (e.g., Emotional and Cognitive) ONLY if it explicitly demonstrates distinct evidence for each type.
2. **Preference**: For most utterances, select the single most dominant engagement type unless there is very clear evidence for multiple.

### CONTEXT (Previous Assistant Turn)
{context_utterance}

### CURRENT USER TURN
{current_utterance}

---
### ANNOTATION DEFINITIONS

**1. E: Emotional Engagement**
- **Description**: A user turn is coded as emotionally engaged when it expresses affective reactions related to the task or learning process, such as interest, curiosity, enjoyment, frustration, or relief.
- **Constraint (Explicit Expression)**: The emotion must be EXPLICITLY stated or strongly implied by tone (e.g., "I am frustrated", "Wow!", "This is annoying", "This is surprising", "That's weird/odd").
- **Examples**: "This is really interesting.", "Nice, now I finally get it!", "Oh, that makes a lot more sense now."
- **Exclude**: Social politeness ("Thanks"), Neutral acknowledgments ("Okay").

**E EDGE CASES (Gratitude / Politeness) — Additive Clarification**
- **NOT Emotional (E=0)**: *thank-only* politeness / acknowledgement with no evaluation or reaction.
    - Examples: "Thanks", "thank you", "thx", "ty", "gracias".
- **Tends to be Emotional (E=1)**: gratitude PLUS any affective reaction / subjective evaluation about the help/result.
    - Trigger cues (any one is enough):
        - Explicit evaluation: helpful / appreciate / really helps / great / awesome / nice / love it / finally / relieved
        - Strong intensity markers: !!, so much, a lot, really, finally
        - Reaction-type statements: "That makes sense now", "Now I get it", "This is awesome"
- **Tie-break**:
    - If the utterance is a single gratitude sentence BUT includes a subjective evaluation (e.g., "helpful", "appreciate", "nice"), label **E=1**.
    - If the utterance is gratitude-only BUT uses strong affect markers (e.g., "!!", ":)", "<3", multiple exclamation marks, elongated words like "thaaaanks"), label **E=1**.
    - Otherwise (plain polite thanks), label **E=0**.
- **Exclude**: Indirect complaints or feedback without explicit emotion (e.g., "Maybe you don't understand me", "That is not what I asked"). These are Cognitive (Evaluation) or Active, not Emotional.
- **Exclude**: Polite *request softeners* using affect-words but functioning as a request, not a reaction (e.g., "I'd love to convert this...", "It would be great if you could..."). Treat these as **not E** unless there is an additional explicit affective reaction.
- **Exclude**: Criticism / dissatisfaction stated as evaluation without explicit emotion words (e.g., "Your code isn't working, easier to do it myself", "You are not answering accurately"). These are typically Cognitive (Evaluation) unless explicit emotion words appear ("frustrated", "annoyed", etc.).
- **Exclude**: Expressions of confusion or lack of understanding (e.g., "I don't get it", "I'm confused", "This is confusing", "I am unsure"). These are **Active (A)** (Clarification Seeking) unless accompanied by strong emotional markers (e.g., "I am so angry that I don't get this").
- **Exclude**: Reports of technical failure (e.g., "It still doesn't work", "I got an error", "nope", "I can't see anything", "it won't run"). These are **Active (A)** or **Constructive (C)** depending on context, NOT Emotional, unless there are explicit emotion words ("frustrated", "annoyed", "angry", "love", etc.).
- **Hard-negative (precision; match Zixin)**: *Realization / comprehension interjections* are NOT Emotional by themselves.
    - Examples: "oh", "ohh", "ohhhh", "ah", "I see", "got it".
    - Only label **E=1** if they also include an explicit affective evaluation (e.g., "oh wow that's cool", "nice!", "awesome") or strong affect markers.
- **Hard-negative (precision; match Zixin)**: *Complaint / rhetorical why-questions* are NOT Emotional unless they contain explicit emotion/affect words.
    - Examples: "why is this so complicated?", "why do I have to do this?", "why so much hassle?".
    - Treat these as **Cognitive** (usually **Active (A)** clarification seeking) if they advance the task.
- **Hard-negative**: *Disengagement / giving up statements* are NOT Emotional unless explicit emotion is stated.
    - Examples: "never mind", "I'm done", "もういいです".
- **Exclude**: Conversational fillers or hesitation markers (e.g., "uhh", "hmm", "wait", "hold on").

**2. C: Cognitive Engagement**
- **Description**: Evidence of mental effort, meaning-making, or strategy use.
- **If Present, classify into ONE Sublevel (Hierarchy: C > A > P)**:

  - **P (Passive)**: Minimal engagement / Receipt of information.
    - **Definition**: The user simply acknowledges receipt or agrees, without adding new content or manipulating the information.
    - **Key Indicators**: "Okay", "I see", "Thanks", "Got it".
    - **Crucial**: If the user just says "Okay, I'll try that" it is **P**.
    - **Crucial**: If the user makes a simple choice from options provided by the LLM (e.g., "Option 1", "I choose the first one") without further explanation, it is **P**.

  - **A (Active)**: Requesting information (Questions).
    - **Definition**: Asking for basic questions that doesn't belong to Constructive (C). Questions that seek definitions, steps, or factual information without generating new inferences should be coded as 'Action'.
    - **Constraint (Relevance)**: Apply this ONLY when there is a real previous assistant turn.
        - If the context is "N/A (First Utterance)", ignore this relevance constraint (first turns can be Active).
        - If there is a prior assistant turn, unrelated topic-switch questions are less likely to be Active.
    - **Constraint (No Task Delegation)**: Requests for the LLM to perform an operation (e.g., "Fix this code", "Write a function", "Rewrite this", "answer the above question") are **NOT Active** unless the user explicitly asks *how* or *why*. Active requires information seeking, not just labor delegation.
        - **Hard-negative (common in this dataset)**: MCQ / quiz answer requests like "answer for the above question" / "give me the answer" are **NOT Active** (and usually **not Cognitive** at all unless the user also explains their reasoning or asks why).
    - **Key Indicators**:
      - Asking "What is X?" (Definition)
      - Asking "How do I fix this error?" (Procedure)
      - **Simple Verification**: "Is this correct?", "Did I do this right?" (Without proposing a new hypothesis).
      - **Clarification Questions**: "Why he doing it?" (Expressing confusion/seeking reason), "I don't understand X".
            - **Answering Clarifying Questions (precision)**: If the assistant explicitly asked for missing details and the user provides **concrete task-relevant info** (values, outputs/errors, environment, file names, code snippets, steps tried), this is **Active (A)** because it advances the task.
                - A bare acknowledgment/receipt ("ok", "got it", "thanks") is **Passive (P)**.
                - A single "yes/no" counts as **Active (A)** only when it directly answers the assistant's explicit yes/no question that changes the next step (e.g., "Are you on Windows?" → "yes"). Otherwise, treat it as **Passive (P)**.
            - **Error / log dumps (precision; reduce C_A FP)**:
                - If the user only pastes an error/log/snippet *without* an explicit question or request for explanation (no "how/why/help"), and it was **not** explicitly requested by the assistant, prefer **no Cognitive label**.
                - If the assistant asked for the error/log/snippet, then it is **Active (A)**.
            - **Correcting Misunderstanding / Restating Requirements (precision)**: If the user corrects the assistant's interpretation **and** states the desired behavior/constraint/expected output, this is **Active (A)**.
                - If it's only a complaint/insult with no substantive correction (e.g., "you don't understand" with no additional detail), do **NOT** force **A** (it is usually **None**, or **E** only if explicit emotion words/markers are present).
            - **Terse preference/correction without a question (reduce C_A FP)**: If the user only gives a short directive like "No, I want X" / "I want both" / "Do it this way" without asking how/why or adding task-relevant reasoning, prefer **Passive (P)** rather than **Active (A)**.
            - **Topic Switch (hard-negative for C)**: If the user abruptly asks a new unrelated question/topic after a prior assistant turn, this is often **None** (no cognitive engagement with the ongoing thread), not **Active (A)**.
    - *Excluded*: If the user SELF-explains why something works or fails. If the user evaluates correctness or tests boundaries. If the user generates hypothetical or counterfactual scenarios. (should be belongs to Constructive)
    - Key Distinction: "Classify as Active (A) ONLY for Open-ended Information Seeking or Procedural Questions where the user does NOT propose their own solution or hypothesis. (e.g., 'How do I install this?', 'What is the error?'). Do NOT include 'Write code for X' (Task Delegation)."
    Examples: 'How do I install this?', 'What is the error?', 'Explain this concept'.
        Distinction: If the user says 'Can I do X?' / 'Is it possible to do X?' / 'Does X support Y?' / 'Will X work if...?' (Feasibility or hypothesis checking), it is **Constructive (C)** (C_C=1, C_A=0). If they ask 'How do I do X?' (procedural how-to), it is **Active (A)**."

        **HARD-POSITIVE FOR CONSTRUCTIVE (C) — Feasibility / Hypothesis Checks**:
        - Label **Constructive (C)** when the user is testing a boundary or feasibility, even if the wording looks like a simple question.
            - Examples: "Is it possible to let StretchBlt support PNG alpha?", "Can AlphaBlend stretch images?", "Does this approach break on empty input?", "Will this work if I switch to X?"
        - These are NOT simple information requests; they are hypothesis/constraint checks.

    **ACTIVE WITHOUT A QUESTION MARK (common in troubleshooting)**:
    - If the user reports they cannot proceed / the suggested step is impossible / something still fails, and it is clearly about the ongoing task (often right after assistant steps), treat this as **Active (A)**.
        - Examples: "I can't see anything", "It still doesn't work", "That didn't fix it", "I'm getting this error: ...", "I can't do that because ...".
    - If the user additionally proposes a diagnosis/hypothesis ("I think it's because ..."), then it becomes **Constructive (C)**.


  - **C (Constructive)**: Generating new ideas or connections. **(Prioritize this if any evidence exists)**
    - **Definition**: The user goes BEYOND the information given. They infer, hypothesize, evaluate, or self-explain.
    - *Scenarios 1*: Evaluation / diagnosis of the assistant's previous output. ( The user tests, questions, or challenges the assistant's prior answer, explanation, or code,  generating evaluative or diagnostic reasoning beyond what was given.) 
        - **Constraint**: Requires user's own reasoning. Merely reporting that the code failed (e.g., "It threw an error", "It didn't work") without explaining *why* or diagnosing the logic is **Active (A)**, not Constructive.
        - *Examples*: "Are you sure this handles empty lists?", "Your loop runs, but I think the condition evaluates to False for zero—can that be right?"
    - *Scenarios 2*: Self-explanation / reflection based on the assistant's explanation. ( The user interprets, reorganises, or explains the assistant's prior explanation or code in their own words, showing internalisation or sense-making beyond what was explicitly stated.) 
        - *Examples*: "So the base case stops the recursion—otherwise the function would keep calling itself forever.", "Ah, I see—because strings are immutable, that assignment creates a new object."
    - *Scenarios 3*: Hypothetical / counterfactual probing building on the assistant's logic (  The user explores conceptual boundaries of the assistant's previous explanation or suggested solution, generating ``what-if'' scenarios or counterfactuals that extend the given reasoning.) 
        - *Examples*: "What if the input were None Would your approach still work?", "If this were running on multiple threads, would the same assumption still hold?", "If we pass no parameters will it be the defaults?"
    - *Scenarios 4*: Pattern / strategy adoption and transfer from the assistant's earlier guidance  ( not very likely to happen) 
        - *Examples*: "I'll use the same dictionary-comprehension pattern here to build the mapping.", "This looks like the dynamic-programming pattern you pointed out earlier."
    - **Remark**: **Included (Classify as Constructive (C) if the user)**: 
        - Proposes a Plan/Approach: Suggests their own plan or hypothesis (e.g., 'Should I use a loop here?').
        - Verifies a Hypothesis: Asks a question to confirm a specific understanding or inference (e.g., 'So, is it true that only Java supports this?', 'Does this mean I don't need parameters?').
        - Critiques/Evaluates: Questions the validity of the assistant's previous response based on evidence, Challenges the assistant's answer  (e.g., 'But the docs say X...','Is this outdated?').
        - Detects Conflicts: Points out inconsistencies (e.g., 'You said X, but my code does Y').
        - **Planning/Goal Setting**: Describes a sequence of steps they intend to take or a specific goal (e.g., 'I will do A, then B...', 'I want to plot a correlation...').
        - **Contextualizing**: Describes a complex context or plan to guide the assistant (e.g., "I have a database X and I want to do Y, then Z...").
    - Key Distinction: Key: Any form of Critical Thinking or Hypothesis Testing is Constructive. Simple 'How to' questions are Active."
        - Hypothesizes: Asks 'Does this mean X?' or 'If I do X, will Y happen?' (Verifying a mental model).
        - Plans: Describes a sequence of steps they intend to take (e.g., 'I will do A, then B...').
        - Transfers: Asks to apply a concept to a new context (e.g., 'How about in C code?', 'Can I do this in IntelliJ?').
        - Refines/Constraints: Evaluates the previous answer and adds specific constraints (e.g., 'That works, but I need it for backend'). **NOTE**: Simple format requests ("Give me numbers", "Show me code") are **Active**, not Constructive.
        - Critiques: Challenges the assistant's answer.
    - Key: If the user adds new information/ideas or structures the task themselves, it is Constructive. Simple 'How to' questions without these elements are Active."

**SUPPLEMENTARY GUIDELINES (CRITICAL FOR ACCURACY)**:
1. **Task Delegation is NOT Active**: If the user simply dumps code and says "fix this" or "write a function for X" without asking *how* or *why*, this is **None**. *Correction*: In this schema, treat pure task delegation as **Active (A)** only if it involves specific constraints or information seeking. If it's just "do this", lean towards **None**.
2. **Definition Questions**: "What is X?" is **Active (A)**. Do not over-interpret it as Constructive unless the user adds their own hypothesis ("Is X like Y?").
3. **Information Seeking vs. Task Completion**:
   - **Active (A)**: "How do I do X?", "What is Y?", "Why did this fail?". The user wants to *know* something.
   - **None**: "Write a poem about X", "Fix this code", "Generate a list". The user wants the AI to *do* something.
   - **Rule of Thumb**: If the user is treating the AI as a tool/worker (delegation), it is None. If the user is treating the AI as a tutor/expert (inquiry), it is A.
                
---
**Output Format (JSON)**:
{{
  "Emotional": true | false,
  "Cognitive": {{
    "present": true | false,
    "level": "P" | "A" | "C"
  }},
  "reasoning": "brief explanation"
}}
"""


def create_assistant_turn_prompt(current_utterance: str, context_utterance: str) -> str:
    return f"""You are an expert in educational discourse analysis. Analyze the ASSISTANT turn based on the following support definitions.

**IMPORTANT GUIDELINES**:
1. **Mutually Exclusive**: S1 and S2 are MUTUALLY EXCLUSIVE.
S2 DEFAULT / TIE-BREAK (critical for precision):
- Default to **S1** unless there is clear, explicit **Pedagogical Value-Add**.
- If you are unsure whether the value-add is truly pedagogical vs just thoroughness, choose **S1**.
- If **no S2 Means (M1–M6)** clearly apply, you MUST label **S1** (not S2).
**S2 INTENT (Choose EXACTLY ONE)**:
- **I1 (Metacognitive / Monitoring / Orientation)**: Helps the learner **monitor correctness** or **decide what to do next**.
    - Includes: “sanity-check” / “make sure” / “ensure” guidance (e.g., checking dimensions/ranges/assumptions), highlighting what to verify, and inviting the user to clarify what they want next.
    - Includes: brief offers like "If you have any specific questions, let me know" when the rest of the turn is *reviewing/monitoring* the user's artifact.
- **I2 (Cognitive / Teaching / Structuring)**: Helps learner make progress by explaining mechanisms, structuring the problem, or teaching a reusable strategy.
- **I3 (Affective / Persistence Regulation)**: Helps sustain/improve emotional engagement, encouraging persistence, reducing frustration.
2. **S1 vs S2 Distinction**:
   - **S1 (Direct Support)**: The assistant fulfills the request (gives code, answer) with only necessary context. The explanation/example/... is just the response to what user has required.
   - **S2 (Scaffolding Support)**: The assistant provides some **Pedagogical Value-Add**.
   - **The "Unnecessary Explanation" Test**: If the assistant didn't give a single confirmed solution or gives the confirmed solution BUT adds an explanation/examples/alternatives/hypothesis that was **not very necessary** for the task but helps the user further understand the concept or move forward (e.g., "I used X because...", "This works like a...", "Or you can consider..."), this counts as **S2**.
   - **For the more detailed distinction between S1 and S2 please refer to the detailed annotation definitions below.**

### CONTEXT (Previous User Turn)
{context_utterance}

### CURRENT ASSISTANT TURN
{current_utterance}

---
### ANNOTATION DEFINITIONS

**S1: Direct Support**
- **Description**: The LLM primarily (1) executes or completes the user's requested task (e.g., writing or fixing code, rewriting text) or (2) provides stand-alone informational content based on users' inquiry (e.g., please give a definition or explanation), without exhibiting the core characteristics of instructional scaffolding.
- **Explanation Rule**: If the assistant explains the code, but the explanation is just "I fixed the variable name" or "Here is the function", it is **S1**. This is just reporting the action.
- **Examples**:
  - directly solve a problem or complete an output (e.g., write full code, fix an error)
  - explain a concept, give definitions, or provide examples **as requested**, without using these to regulate the learner's process.

**S2: Scaffolding Support**
- **Description**: Temporary, adaptive support that enables the learner to accomplish a task or understanding they could not yet manage alone. It actively regulates or structures the learner's task performance.
- **Key Elements**: We focus on the assistant response that beyond fulfill the task requirement by the user to see if any hints to show some kinds of extra support that has **Pedagogical Value-Add**, like 'Contingent, Transfer of Responsibility, Fading' effect. 
- **Important**: We only look for the scaffolding components! As long as they are clearly present, no matter if the response has direct support to user request, we also label it with corresponding scaffolding labels. But still you need to make sure that the LLM scaffolding satisfies the **Pedagogical Value-Add**, e.g.,  three characteristics (Contingent, Transfer of Responsibility, Fading).
- **Exclusive (CRITICAL)**: **Standard Politeness/Closings**: Phrases like "If you have any other questions, feel free to ask!", "I hope this helps!", or "Happy to help!" are **S1** (Social/Polite) and should NOT trigger S2.
    - **But**: explicit affect regulation / encouragement (e.g., "Don't worry", "You're close", "This can feel daunting", "No problem—we'll figure it out", "Let's fix it") can legitimately support persistence and can contribute to **S2 (I3)** even if the user did not use emotion words—especially when the user signals being stuck/uncertain (e.g., "I don't know where to start").
- **Hard-negative (missing info requests)**: If the assistant is only requesting missing information needed to proceed (e.g., "Please paste the SQL query", "Can you share the full stack trace?", "Which version are you on?") with no pedagogical strategy/rationale, label **S1**.
    - It becomes **S2** only if the assistant frames the request as part of a problem-solving strategy (e.g., "Paste the full stack trace because the top frame usually shows the root cause; then we can isolate X") or offers structured next steps.
- **Exclusive**: For the cases that it has a single sentence at the end of response to work as an adds-on explanation to the code and ask for further questions, doesn't count as S2 as it mainly serve as a common ending of assistant response. E.g., "In this code, xxxx, Let me know if you have any other questions!" 
- **Exclusive**: For the cases that the user specificlly ask for advise, opinions, if the assistant mainly explain things, it is more likely to be S1. If the assistant also give examples that the users didn't ask for, then it can be S2.
- **Exclusive**: For the cases that user ask assistant to rewrite code in new format, if user didn't provide full code (e.g., it is the code in Excel), the assistant give very detailed instruction without knowledge explanation, and for user side he can simply follow the steps to finish the task, it should be S1.
- **Exclusive**: For the cases that user ask for resources/suggestions (e.g., "is there an online compiler where i can run it?") and assistant response with several options with brieft introduction to each, this has no very strong educational purpose and should be considered as S1, without M4!
- **Exclusive**: For the cases that the assistant give an answer code and have a very brief one line explanation (e.g., "This code ... Make sure ...") rather than extra block with very clear detailed code rationale explanation, it is just S1!
- **Exclusive**: Procedural Steps: "For 'How-to' requests, a structured step-by-step guide (e.g., '1. Open settings, 2. Click button') is S1 (Direct Support). It becomes S2 ONLY if the assistant explains the underlying rationale for specific steps (e.g., 'We set this flag to avoid race conditions because...') rather than just stating the action."
- **Exclusive**: Code Description: "Explaining what the code does (e.g., 'This line imports pandas', 'This loop iterates over the list') is S1. This is merely describing the provided solution. S2 requires Conceptual Explanation—explaining why a specific approach was chosen or how it works under the hood."
- **Exclusive**: Refined "Value-Add" Test: "To count as S2, the 'extra' information must be Conceptual (deepening understanding) or Strategic (teaching a problem-solving approach). Mere Descriptive detail (e.g., a detailed definition with a list of features) or Procedural detail (e.g., a long list of steps) is S1."

S2 HARD-NEGATIVE (reduce false positives on "deliverables") — Additive Clarification:
- If the user primarily asks for a **deliverable** (e.g., "give me test cases", "come up with examples", "list options", "generate a template", "provide a set of items") and the assistant mainly **produces the deliverable** (lists/templates/examples) with little/no pedagogical regulation, label **S1**.
- If the assistant simply produces *more* deliverables (e.g., additional test cases/examples) and only adds light praise/validation ("good", "here are a few more"), that is still typically **S1**.
- **But (match human labels / boost recall)**: if the assistant gives **specific evaluative feedback** on the user's attempt (e.g., "That's a great start", "Your code has a small issue", "Good catch") **and** uses it to move the user forward (a concrete correction, a next step, or a reusable way to proceed), this is **S2** with **M1** (and often **M3**).
- In these deliverable-style answers, only label **S2** if there is clear **Pedagogical Value-Add**, such as:
    - explicit **why/how** mechanism or rationale (beyond just presenting the items), or
    - a **problem-solving strategy** the user can reuse (not just a recipe), or
    - prompting the user to **choose/reflect/justify** (transfer of responsibility).
- **Exception (Learning Plan / Process Guidance)**: If the assistant provides a **process** for how to create the deliverable (e.g., steps to design test cases, a reusable template + how to use it, or how to generate your own examples), treat this as **S2** (usually **M3**, sometimes **M4**), even if it contains lists.
- Tie-break: If unsure between S1 vs S2 for deliverable/list answers, prefer **S1**.

- **Inclusive**: **Troubleshooting/Debugging**: If the assistant teaches or structures a debugging process (e.g., "First check X, then check Y because...", or "Try A; if that fails, check B") this is **S2**.
    - A bare request for logs/code/errors ("paste X") is **S1** unless it includes strategy/rationale.
- **Inclusive (narrowed)**: Pure “conversation repair” / “resend your message” / “please share the missing query” is **S1** by default.
    - It becomes **S2 (often I1)** only if the assistant adds pedagogical value-add (why the info matters, what to look for, or a structured plan after receiving it).
- **Inclusive**: For the special cases that the user only input code snippet and the assistant explain the code to the user, it can be considered as S2 with explanation.
- **Inclusive**: For the special cases that the user ask for some concept and the assistant give some example beyond the users' request (e.g., the user ask "java 8 features" and the assistant provide example while giving explanation, the example should be considered as S2 with M5/M2...)
- **Inclusive**: For the special cases that the assistant hypothesis the users' status and challenges and give some alternative suggestions (e.g., "However, if you're looking to check the status of a service on a Linux server, you might want...") This should be considered as S2 with Hinting/Instructing based on the detailed content.
- **Inclusive**: For the special cases that the assistant "provide some extra insights" beyond pure answering the required questions, it might be considered as S2 with Hinting/Modelling/Explanation.
- **Inclusive**: For the special cases that the assistant provide direct solve of the requirement and specifically said it is just a demo/basic example (E.g., "This is a basic example and you might need to adjust it according to your specific requirements"), this should be considered as S2 with Modelling.
- **Inclusive (adjusted for recall)**: Feedback on the user's attempt (M1) is **S2** when it is **specific** (tied to the user's prior action/idea/code) and is paired with forward motion (a concrete correction, a next step, or a reusable way to proceed). Simple generic praise/validation with no forward motion (or only producing more deliverables) is typically **S1**.
- **Inclusive**: For the special cases that the assistant provide the whole code as required by the user but also provide extra block of explanation that user didn't ask for, it should be S2 with Explanation.
- **Inclusive**: For the special cases that the assistant response to the user's yes/no question and also provide explanation with detailed explanation of knowledge behind, it should be considered as S2 with explanation.
- **Inclusive**: For the special cases that the assistant provide answer with extra reference links, it should be considered as S2 with hinting.
- **Inclusive**: For the special cases that the user input a MCQ and the assistant give the answer and also have very detailed explanation of each option, it might be considered as S2 with explanation.



**IF S2 IS SELECTED, DETERMINE INTENT AND MEANS:**

**S2 INTENT (Choose ONE or Multiple)**:
- **I1 (Metacognitive)**: Helps learner maintain focus, clarify goals, or decide what to tackle next.
    - **Definition**: The assistant helps the user make choices/decisions about the learning path, rather than deciding the next step itself.
    - **Priority**: If unsure between Metacognitive and Cognitive, prioritize **Cognitive (I2)**.
    - **Scope**: Includes clarifications or explanations if they are provided to support the metacognitive goal (e.g., explaining options to help the user decide).
    - **Example**: "Before we proceed, which part of the error message do you want to focus on first?"

**I1 DETECTION CHECKLIST (to avoid false negatives) — Additive Clarification**
Label **I1** when the assistant is primarily helping the user **orient / decide / clarify requirements** before proceeding.
Common hard-positive patterns (any one is enough to include I1 if S2 is selected):
1. **Goal/Requirement Clarification**: asks what the user wants, what constraints matter, or what the expected output/behavior is.
    - e.g., "What are you trying to achieve?", "What output do you expect?", "Which environment/version?"
2. **Choosing Focus / Next Step Options**: offers options and asks the user to pick what to tackle first.
    - e.g., "Do you want to focus on X or Y first?", "Which part is most confusing?"
3. **Filling Missing Information (to proceed)**: asks for missing details to diagnose/continue.
    - e.g., "Can you share the error message/logs?", "Can you paste the full stack trace?", "Which file/config?"
4. **Conversation Repair / Message Cut-off**: notices incomplete input and requests resend/clarification.
    - e.g., "It looks like your message got cut off—can you resend?" (This is I1, not just social.)

Hard-negative for I1:
- If the assistant **directly explains the concept/solution** without asking the user to choose/clarify anything, that is usually **I2**, not I1.
- **I2 (Cognitive)**: Helps learner make progress by providing explanatory, structuring the problem space, reducing complexity, highlighting elements. (e.g., "Let's just focus on the function that builds the request body.", "Think of a stack like a pile of plates: you always take from the top first. Keeping that picture in mind will help when you trace this recursion call.")

I2 CLARIFICATION (to reduce false positives on S2):
- **I2 requires pedagogical structuring/explanation**. A long list of items, examples, or a comprehensive answer is still **S1** unless it explicitly teaches concepts/strategy beyond what was requested.
- If the user asks for a concrete deliverable (e.g., "give me test cases", "list features"), and the assistant mainly *produces the deliverable*, that is typically **S1**, not I2.

I2 vs I3 DISAMBIGUATION:
- If the assistant is primarily **teaching/explaining/structuring the technical problem**, that is **I2** (even if the tone is friendly).
- If the assistant is primarily **regulating emotions / encouraging persistence / reducing frustration** (and usually references feelings, difficulty, being stuck), that is **I3**.
- Many turns can include both, but only include **I3** when the affective component is explicit and functional (not just politeness).
- **Priority rule (match human labels / boost recall)**: If the assistant contains **explicit I3 cues** (e.g., "don't worry", "this can feel daunting", "you're close", "let's fix it", "you're on the right track", "that's a great start", "good catch") that are not mere closings, then choose **I3** even if the rest of the message is also technical/teaching.
- If the assistant opens with an encouragement + collaboration move like "Let's fix it" / "Let's work through it" / "That's a great start" and then provides technical help, this should still be **I3** (not I2) under this taxonomy.
- **Expanded I3 cue list (boost recall)**: also treat these as I3 cues when they function to sustain motivation/persistence:
    - "I'm here to help", "we'll figure it out", "no worries", "you've got this", "good job", "nice work", "great question", "let's fix this", "hang in there", "totally normal/common"
    - a supportive opening sentence paired with forward motion (e.g., "It can feel daunting at first, but don't worry—here's how to start...")
- **I3 (Affective)**: Helps sustain/improve emotional engagement, encouraging persistence, reducing frustration. (e.g., "You're quite close—let's try one more small change together.", "It's normal to get this kind of error. Let's start with the simplest possible cause.") **Remark:** The affect support should also be moving the learner forward! This intent is likely with 'Feeding Back' Mean (M1).

I3 CHECKLIST (improve precision):
- Include **I3** when the assistant explicitly supports persistence / reduces intimidation / normalizes difficulty ("daunting", "stuck", "don't worry", "you're close", "let's fix it").
- Also include **I3** for explicit progress-affirming encouragement that functions to sustain motivation (e.g., "That's a great start", "You're on the right track", "Nice job", "Good catch") — not just politeness.
- Include **I3** for apologies ONLY when the apology explicitly acknowledges the user's frustration/confusion/difficulty AND provides reassurance/encouragement to keep going (e.g., "Sorry this is frustrating — let's fix it together"). A generic apology alone is NOT I3.
- Typical I3 cues: "I know this is frustrating", "Don't worry", "You're very close", "This is common", "No problem—we'll figure it out".
- Hard negatives for I3 (do NOT label I3):
    - Long, helpful, but purely technical/procedural content with only generic friendliness.
    - Standard closings (“Happy to help”, “Let me know if you have questions”) and generic apologies (“I apologize…”, "Sorry") that do NOT mention the user's difficulty/feelings and do NOT include reassurance.
    - Praise/validation that is only confirming correctness of content with no motivational function (e.g., a terse "Yes, correct.")

        - **Exclude**: Standard polite closings ("Happy to help", "Let me know if you have questions") or generic apologies ("I apologize for the error"). These are Social, not Affective Scaffolding.

    I1 vs I2 DISAMBIGUATION (fix I1 under-detection):
    - Prefer **I1** when the assistant is primarily doing **review/monitoring** of the user's artifact ("seems correct", "make sure", "ensure", "check that X aligns", "verify range [0,1]", "confirm shapes") rather than teaching a new mechanism.
    - Prefer **I2** when the assistant primarily explains **how/why** something works or teaches a reusable strategy/mechanism.


**S2 MEANS (Select ALL that apply)**:
- NOTE: Select ALL applicable means. Do NOT include M4 unless the M4 gate is satisfied.
**SUPPLEMENTARY GUIDELINES (CRITICAL FOR ACCURACY)**:
- **M1 (Feeding back)**: Providing evaluative feedback on the user's previous action, hypothesis, or understanding.
    - **Includes**: **Validation**: Explicitly confirming the user's understanding (e.g., "Yes, you are correct", "That is a good point").
    - **Includes**: **Evaluation**: Assessing the user's code or logic (e.g., "Your loop is correct, but the condition is wrong").
    - **Includes (boost recall)**: **Error/Issue Call-out**: "Your code has a small issue", "The problem is in X", "You're close—this part needs to change".
    - **Includes (boost recall)**: **Progress-affirming evaluation tied to user work**: "That's a great start", "Good catch", "You're on the right track" when it is about the user's attempt (not generic friendliness).
    - **Excludes**: **Social/Polite**: "I apologize for the confusion", "I'm sorry", "You're welcome". (This is NOT pedagogical feedback).
    - **Excludes**: **Self-Correction**: The assistant correcting its own previous mistake is NOT M1.
    - **Excludes**: **Generic Acknowledgment**: "I see", "Okay", "Got it", "I have noted this down". Simple confirmation of receipt is NOT M1.
    - **Excludes**: **Standard MCQ Answers**: "Statement 1 is True", "Statement 2 is False". This is **S1** (Direct Support) unless the assistant explicitly corrects a user's *misconception* or *prior hypothesis* (e.g., "You might think X, but actually Y...").
- **M2 (Hinting)**:  Providing partial information, cues, or clues that help the learner move forward, without explicitly supplying the entire solution or stating the exact action to take.
    - **Includes**: **Troubleshooting Guidance**: Guiding the user to isolate the issue (e.g., "Let's break down the error...", "Could you provide the error message so we can debug?", "Check if the file exists").
    - **Includes**: **Hypothesis Generation**: Offering a possible explanation when the answer is uncertain (e.g., "It might be a local term...", "Could it be that...?").
    - **Includes**: **Suggestions/Alternatives**: "You could also consider using X..." (when not explicitly asked for).
    - **Includes**: **References**: "See the docs for X" (if encouraging exploration).
    - **Excludes**: **Capability Redirects**: "I cannot create animations, but I can generate an image." (This is S1/None).
    - **Excludes**: **Direct Answers**: If the user asks "Is there a way?" and the assistant says "Yes, do this...", it is S1.

M2 PRECISION NOTES (reduce false negatives):
- Include **M2** when the assistant provides **optional alternatives, suggestions, or partial paths** the user can choose from ("You could try X", "another approach is Y", "it might be due to Z").
- Include **M2** when the assistant suggests **practice items / resources / next learning actions** (e.g., "try these exercises", "here are scenarios to test", "use a template to write your own cases") as a way to help the learner progress.
- Include **M2** when the assistant directly provides practice items (e.g., a set of exercises, test-case scenarios, practice prompts) for the user to work through — even if sample solutions/snippets are included.
- Also include **M2** when the assistant gives **troubleshooting guidance as pointers** ("check X", "verify Y") *without* fully resolving or providing the finished solution/code.
- If the assistant is mostly delivering a finished answer/solution or a full step-by-step recipe, that is usually **S1** (not M2).
- **M3 (Instructing)**: Providing explicit steps or strategies to *structure* the task or *teach a process*.
    - **Constraint (Generalizability)**: Prefer process/strategy, but in coding/debugging it ALSO includes concrete corrective directives that teach *what to change* (e.g., "move the swap outside the inner loop", "reset mini each outer iteration") even if code is also shown.
    - **Includes**: **Strategic Directives**: High-level instructions on how to fix a problem (e.g., "You need to declare the function before main()").
    - **Includes**: **Process/Strategy**: "To debug this, first isolate the function, then print the variables..." (Teaches a debugging strategy).
    - **Precision gate**: Prefer **M3** when the content is **actionable** (clear next actions / what to do / what to change). Numbered sections that are primarily conceptual overview ("how X works") without telling the user what to do are usually **M4**, not **M3**.
    - **Excludes**: **Recipe Steps**: "1. Open file. 2. Paste code." (This is S1 Direct Support).
    - **Excludes**: **Requests for Information**: "Could you provide the error message?" is **M2 (Hinting/Troubleshooting)** or **M6 (Questioning)**, NOT M3.
    - **Excludes**: **Direct Solutions**: "Here is the code to fix it" is **S1**.
- **M4 (Explaining)**: Detailed, elaborated information to clarify a concept/rationale.
    - **Constraint (Pedagogical Value)**: The explanation must go BEYOND merely describing the provided solution. It must explain *concepts*, *underlying logic*, or *reasoning* that has learning value.
    - **Includes**: **Rationale**: Explaining why a specific approach was chosen over others (e.g., "We use a set here to ensure uniqueness...").
    - **Includes**: **Conceptual**: Explaining how a concept works (e.g., "Recursion works by...").
    - **Excludes**: **Code Description**: "This line imports pandas" (S1).
    - **Excludes**: **Feature Lists**: Lists of features or pinouts (e.g., "Pin 1 is RX, Pin 2 is TX") are **S1 (Direct Support)** unless they explain *how* the feature works internally.
    - **Excludes**: **Introductory Fluff**: "Here is how you can do it using library X" is S1.
    - **Excludes**: **Step Descriptions**: "First, create an animation sequence" is M3 (Instructing) or S1, not M4 (Explaining), unless it explains *why* that step is needed conceptually.

**M4 GATE (to reduce false positives) — Additive Clarification**
Only include **M4** if the assistant provides at least one explicit **WHY/HOW** statement that goes beyond the immediate answer.
- **Must-have signal** (any one):
    - "because ..." / "this happens when ..." / "the reason is ..." / "under the hood ..." / "conceptually ..." / "why we do this ..." / "the issue is ..." / "the problem lies in ..." / "this is due to ..."
    - Explains a mechanism, rationale, tradeoff, or underlying concept.
- **Minimum depth (precision)**: A single short causal clause attached to a direct fix (e.g., "Change X because Y") is often still **S1/M3**. Prefer **M4** only when the assistant explains a mechanism/principle that generalizes beyond the immediate step.
- **Hard negatives (do NOT count as M4)**:
    1. **Definition / basic fact answer** (even if well-worded): e.g., "Single-line comment in Python is #".
    2. **Recipe / step list** without rationale (that is S1 or M3).
    3. **Describing what code does line-by-line** ("this line imports...", "this loop iterates...") without explaining why/how it works.
    4. **Feature lists / enumeration** without mechanism or reasoning.
    5. **Generic filler explanations** ("This allows you to..." without any deeper rationale/mechanism).

If unsure between **M4** and non-M4, prefer **NOT** adding M4.
- **M5 (Modeling)**: Demonstrating a sample approach/strategy to emulate (but not directly help the user to solve the task).
    - **Constraint (Purpose & Presentation)**: Focus on the LLM's stated intent.
        - **Classify as M5**: If the LLM explicitly introduces the code as a demo/example *before* providing it (e.g., "Here is an example of how to do X...", "Let me show you a pattern you can use..."). The intent is clearly to show a structure for the user to learn/adapt.
        - **Do NOT Classify as M5**: If the LLM provides a solution and only adds a disclaimer *afterwards* like "This is just an example, you need to adapt it to your specific case." This is often just a liability/correctness disclaimer for a Direct Support (S1) response, lacking strong pedagogical intent.
    - **Excludes**: **Direct Solutions**: If the user asks "Write code to do X" and the assistant writes it, that is **S1**, even if it calls it an "example". M5 is for *unrequested* or *analogous* examples used to teach a pattern.
    - **Excludes**: **Requested Examples**: If the user explicitly asks "Give me an example of X", the assistant providing it is **S1** (Direct Support).
    - **Includes**: **Simplified/Analogous Models**: "Here is a simplified version to show the logic..." (when the user asked for the full complex solution or was stuck).
    - **Examples**: "Here's how I'd handle a small version of the problem: You can apply the same pattern to your full input.", "Let me sketch a working example using the same logic."
- **M6 (Questioning)**: Asking the user questions to advance progress.
    - **Includes**: **Clarification / Info-gathering**: asking for missing info needed to proceed (error messages, logs, code, versions, environment, repro steps, constraints, preferences).
    - **Includes**: **Checking understanding / confirmation**: "Does that make sense?", "Is that what you meant?", "Can you confirm X?"
    - **Includes**: **Reflection / prompting thinking**: "What do you think is causing...?", "Why did you choose this approach?"
    - **Includes**: **Open-ended elicitation / continuation**: "What help do you need?", "What would you like to do next?", "Anything else you'd like to know/add?"
    - **Excludes**: **Purely social / no-task questions** (e.g., greetings/small talk) that do not move the user's task or understanding forward.

**SUPPLEMENTARY GUIDELINES (CRITICAL FOR ACCURACY)**:
1. **The "Value-Add" Test (S2)**: The core distinction is **Pedagogical Value**.
   - **S1**: The assistant gives the answer/code. Any explanation/examples is just for directly or answer the users' requirements more clearly. Comprehensive answers (e.g., listing all options, giving a full example) are still S1 if they directly address the prompt.
   - **S2**: The assistant gives the answer/give the hypothesis/provide some alterantive ways for the user to explore (the user didn't specifically ask for multiple ways) **AND** have some pedagogical value. It explains *why* it works, *how* the concept applies, or *structures* the approach beyond the user's request.
.
2. **M2 (Hinting)**: Includes providing *suggestions*, *alternatives*, or *references* (e.g., "You could also try X", "Check the docs for Y").
3. **M3 (Instructing)**: Includes step-by-step guides that teach a *process* (e.g., "First do A, then B...").
4. **M5 (Modeling)**: Includes providing code snippets or examples that the user is expected to adapt.
5. **M4 (Explaining)**: Explaining the *underlying logic*, *concepts*, or *reasoning*. "Practical" explanations (e.g., why a specific flag is used) ARE M4 if they help understanding.


---
**Output Format (JSON)**:
{{
  "Support_Type": "S1" | "S2" | "None",
  "S2_Details": {{
    "Intent": ["I1", "I2", "I3"] | null,
        "Means": ["M1", "M2", "M3", "M4", "M5", "M6"] | null
  }},
  "reasoning": "brief explanation"
}}
"""

// ==========================================
// STUDY MATERIALS (Proofs + Questions + Quiz)
// ==========================================

const PRESET_QUESTIONS_A = [
    {
        id: 1,
        text: "What does 'monadic' mean in this proof?",
        scaffoldType: "explaining"
    },
    {
        id: 2,
        text: "What does 'triadic' mean?",
        scaffoldType: "explaining"
    },
    {
        id: 3,
        text: "Why does the proof show that (4j+1)(4k+1) expands to 16jk + 4j + 4k + 1?",
        scaffoldType: "hinting"
    },
    {
        id: 4,
        text: "How does the idea of 'product of monadic numbers' link to the rest of the proof?",
        scaffoldType: "instructing"
    },
    {
        id: 5,
        text: "Why does the proof assume there are only finitely many triadic primes?",
        scaffoldType: "hinting"
    },
    {
        id: 6,
        text: "Why do p₂, p₃, ..., pₙ not divide M?",
        scaffoldType: "hinting"
    },
    {
        id: 7,
        text: "Why does the proof mention that 3 does not divide M?",
        scaffoldType: "hinting"
    },
    {
        id: 8,
        text: "Why does the proof state that 2 does not divide M?",
        scaffoldType: "explaining"
    },
    {
        id: 9,
        text: "How does the proof conclude that M must be monadic?",
        scaffoldType: "instructing"
    },
    {
        id: 10,
        text: "What is the contradiction that completes the proof?",
        scaffoldType: "instructing"
    },
    {
        id: 11,
        text: "Can you give me an example of a triadic number?",
        scaffoldType: "modeling"
    },
    {
        id: 12,
        text: "What is the logical sequence of steps in this proof?",
        scaffoldType: "instructing"
    }
];

const PRESET_QUESTIONS_C = [
    { id: 1, text: "What does \"p divides (4n^2+1)\" mean here?", scaffoldType: "explaining" },
    { id: 2, text: "Why is it enough to rule out p = 2 and p \u2261 3 (mod 4)?", scaffoldType: "hinting" },
    { id: 3, text: "What is the role of the substitution y = 2n?", scaffoldType: "instructing" },
    { id: 4, text: "How do we go from y^2 + 1 \u2261 0 (mod p) to y^2 \u2261 -1 (mod p)?", scaffoldType: "explaining" },
    { id: 5, text: "Where exactly is Fermat's Little Theorem used?", scaffoldType: "hinting" },
    { id: 6, text: "Why does assuming p = 4k + 3 create a contradiction?", scaffoldType: "instructing" },
    { id: 7, text: "How does the exponent p-1 become 4k+2 under the assumption p=4k+3?", scaffoldType: "hinting" },
    { id: 8, text: "Why is (-1)^{2k+1} = -1?", scaffoldType: "explaining" },
    { id: 9, text: "Can you summarize the proof strategy in 2-3 steps?", scaffoldType: "instructing" },
    { id: 10, text: "What is the precise contradiction at the end?", scaffoldType: "instructing" },
    { id: 11, text: "Can you give a small numeric example to illustrate congruence mod p?", scaffoldType: "modeling" },
    { id: 12, text: "What do the line labels (L1)-(L6) correspond to in the argument?", scaffoldType: "explaining" },
];

// D (Histograms) does not currently ship preset self-explanation questions.
// We'll add them later once the fully symmetric study flow is wired.
const PRESET_QUESTIONS_D = [];

// E (Food histogram data-cycle) does not currently ship preset self-explanation questions.
const PRESET_QUESTIONS_E = [];

// Shared comprehension test: 7 items (Q1–Q4) from Formative Assessment: Linear Regression. Used by both Proof A and Proof C.
const QUIZ_DATA_LINEAR_REGRESSION = [
    {
        id: 1,
        q: "Choose the statement you most agree with about the scatterplot.",
        opts: [
            "There appears to be a weak negative correlation.",
            "There appears to be a strong negative correlation.",
            "There appears to be a positive correlation.",
            "There appears to be a perfect correlation."
        ],
        ans: 2,
        image: "img/quiz-a/q1.png"
    },
    {
        id: 2,
        q: "A strong negative correlation would have an r-value that is closest to:",
        opts: ["−1", "−0.5", "0.5", "1"],
        ans: 0
    },
    {
        id: 3,
        introOnly: true,
        q: "Twenty-nine individuals are represented by the points in the chart below. The x-axis indicates the number of years worked for a particular company, and the y-axis represents salary. The questions on the next 3 parts will focus on this chart.",
        image: "img/quiz-a/q3-intro.png"
    },
    {
        id: 4,
        label: "3.1",
        q: "Individuals at this company should expect that their salaries will increase about ____ every 2 years.",
        opts: [
            "$10,000",
            "$20,000",
            "$30,000",
            "$40,000"
        ],
        ans: 1,
        image: "img/quiz-a/q3-1.png"
    },
    {
        id: 5,
        label: "3.2",
        q: "Use the predictor function to calculate how much money you would expect an employee with 15 years of experience to earn.",
        opts: [
            "$142,000",
            "$167,000",
            "$194,000",
            "$372,000"
        ],
        ans: 1,
        image: "img/quiz-a/q3-2.png"
    },
    {
        id: 6,
        label: "3.3",
        q: "Use the predictor function to determine about how much money would you expect an employee with no experience to earn.",
        opts: ["$0", "$15,000", "$20,000", "$25,000"],
        ans: 3,
        image: "img/quiz-a/q3-3.png"
    },
    {
        id: 7,
        label: "4",
        q: "The chart below shows some restaurant data. Describe the relationship between dollars spent and dollars tipped.",
        opts: [
            "There is a moderate positive relationship: as the bill increases, the tip tends to increase.",
            "There is a moderate negative relationship: as the bill increases, the tip tends to decrease.",
            "There is no clear relationship between the bill and the tip.",
            "The tip remains approximately constant regardless of the bill amount."
        ],
        ans: 0,
        image: "img/quiz-a/q4.png"
    },
    {
        id: 8,
        label: "Attention check",
        q: "Attention check: to show you are paying attention, please select option C.",
        opts: [
            "Option A",
            "Option B",
            "Option C",
            "Option D"
        ],
        ans: 2
    }
];

const QUIZ_DATA_A = QUIZ_DATA_LINEAR_REGRESSION;

const QUIZ_DATA_C = QUIZ_DATA_LINEAR_REGRESSION;

// D: Histogram interpretation quiz (6 items).
// Note: Q4 has an overall context figure in the source, but the figure itself is not shown in the quiz.
// We include the context statement in each Q4 item stem, per experiment design.
const QUIZ_DATA_D = [
    // Q3.* (hours of TV per week) — same histogram image reused
    {
        id: 1,
        label: "3.1",
        q: "A teacher surveys her students on how many hours of TV they watch per week. (See display for results.) How many students did the teacher survey?",
        opts: ["8", "12", "18", "26"],
        ans: 3,
        image: "img/quiz-e/q3.png",
    },
    {
        id: 2,
        label: "3.2",
        q: "A teacher surveys her students on how many hours of TV they watch per week. (See display for results.) How many students watch 13 hours of TV per week?",
        opts: ["0", "1", "2", "3", "4"],
        ans: 0,
        image: "img/quiz-e/q3.png",
    },
    {
        id: 3,
        label: "3.3",
        q: "A teacher surveys her students on how many hours of TV they watch per week. (See display for results.) How many students watch fewer than 4 hours of TV per week?",
        opts: ["4", "9", "13", "17"],
        ans: 2,
        image: "img/quiz-e/q3.png",
    },
    {
        id: 4,
        label: "3.4",
        q: "A teacher surveys her students on how many hours of TV they watch per week. (See display for results.) How many students watch 10 or more hours of TV per week?",
        opts: ["1", "2", "3", "8"],
        ans: 2,
        image: "img/quiz-e/q3.png",
    },
    // Q4.* (mile run times) — same histogram image reused
    {
        id: 5,
        label: "4.1",
        q: "Context: The display below represents the distribution of mile run times for a sample of adult women.\n\nTrue or False: The number of women in the sample who could run a mile in under 10 minutes is six.",
        opts: ["True", "False"],
        ans: 1,
        image: "img/quiz-e/q4.png",
    },
    {
        id: 6,
        label: "4.5",
        q: "Context: The display below represents the distribution of mile run times for a sample of adult women.\n\nTrue or False: The majority of the women in the sample could run a mile in under 11.5 minutes.",
        opts: ["True", "False"],
        ans: 0,
        image: "img/quiz-e/q4.png",
    },
    {
        id: 7,
        label: "Attention check",
        q: "Attention check: please select False for this item.",
        opts: ["True", "False"],
        ans: 1,
    },
];

// E (food data-cycle) shares the same histograms comprehension quiz as D.
const QUIZ_DATA_E = QUIZ_DATA_D;

const STUDY_PROOFS = {
    A: {
        id: 'A',
        name: 'A',
        quizTitleHint: 'Refer to the data investigation (A) on the left if needed.',
        presetQuestions: PRESET_QUESTIONS_A,
        quizData: QUIZ_DATA_A,
    },
    C: {
        id: 'C',
        name: 'C',
        quizTitleHint: 'Refer to C on the left if needed.',
        presetQuestions: PRESET_QUESTIONS_C,
        quizData: QUIZ_DATA_C,
    },
    D: {
        id: 'D',
        name: 'D',
        quizTitleHint: 'Refer to D on the left if needed.',
        presetQuestions: PRESET_QUESTIONS_D,
        quizData: QUIZ_DATA_D,
    },
    E: {
        id: 'E',
        name: 'E',
        quizTitleHint: 'Refer to E on the left if needed.',
        presetQuestions: PRESET_QUESTIONS_E,
        quizData: QUIZ_DATA_E,
    },
};

function getCurrentProofId() {
    return state?.currentProofId || 'A';
}

function getPresetQuestions() {
    const proof = STUDY_PROOFS[getCurrentProofId()] || STUDY_PROOFS.A;
    return proof.presetQuestions;
}

function getQuizData() {
    const proof = STUDY_PROOFS[getCurrentProofId()] || STUDY_PROOFS.A;
    return proof.quizData;
}

function getQuizHintText() {
    const proof = STUDY_PROOFS[getCurrentProofId()] || STUDY_PROOFS.A;
    return proof.quizTitleHint;
}

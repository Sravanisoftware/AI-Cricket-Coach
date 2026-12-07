import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Award, CheckCircle2, Sparkles, XCircle } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { quizApi } from "../api/endpoints";
import { Badge, Button, Card, ErrorBanner, Select } from "../components/ui/UI";

const QUIZ_CATEGORIES = [
  { value: "batting", label: "Batting" },
  { value: "pace_bowling", label: "Pace Bowling" },
  { value: "spin_bowling", label: "Spin Bowling" },
  { value: "fielding", label: "Fielding & Keeping" },
  { value: "tactics", label: "Match Tactics" },
  { value: "laws_of_cricket", label: "Laws of Cricket" },
  { value: "fitness", label: "Fitness & Prehab" },
];

export default function QuizzesPage() {
  const queryClient = useQueryClient();
  const [genForm, setGenForm] = useState({
    category: "batting",
    difficulty: "club",
    num_questions: 5,
  });
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [attemptResult, setAttemptResult] = useState(null);

  const { data: quizzes = [] } = useQuery({ queryKey: ["quizzes"], queryFn: quizApi.list });
  const { data: attempts = [] } = useQuery({
    queryKey: ["quiz-attempts"],
    queryFn: quizApi.attempts,
  });

  const generateMutation = useMutation({
    mutationFn: quizApi.generate,
    onSuccess: (createdQuiz) => {
      queryClient.invalidateQueries({ queryKey: ["quizzes"] });
      setActiveQuiz(createdQuiz);
      setAnswers({});
      setAttemptResult(null);
    },
  });

  const submitMutation = useMutation({
    mutationFn: ({ quizId, answerList }) => quizApi.submit(quizId, answerList),
    onSuccess: (res) => {
      setAttemptResult(res);
      queryClient.invalidateQueries({ queryKey: ["quiz-attempts"] });
    },
  });

  const startQuiz = (quiz) => {
    setActiveQuiz(quiz);
    setAnswers({});
    setAttemptResult(null);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!activeQuiz) return;
    const answerList = activeQuiz.questions.map((_, idx) => answers[idx] ?? 0);
    submitMutation.mutate({ quizId: activeQuiz.id, answerList });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Cricket Coaching Quizzes</h1>
        <p className="text-sm text-slate-400">
          Test your tactical, biomechanical, and MCC Laws knowledge with curated or Gemini-generated
          quizzes.
        </p>
      </div>

      {/* Generate Quiz */}
      <Card>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            generateMutation.mutate({
              ...genForm,
              num_questions: Number(genForm.num_questions),
            });
          }}
          className="space-y-4"
        >
          <div className="flex items-center gap-2 text-sm font-semibold text-emerald-400">
            <Sparkles className="h-4 w-4" />
            Generate AI Coaching Quiz (RAG + Gemini)
          </div>
          {generateMutation.isError && (
            <ErrorBanner message={extractErrorMessage(generateMutation.error)} />
          )}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <Select
              label="Category"
              value={genForm.category}
              onChange={(e) => setGenForm({ ...genForm, category: e.target.value })}
            >
              {QUIZ_CATEGORIES.map((c) => (
                <option key={c.value} value={c.value}>
                  {c.label}
                </option>
              ))}
            </Select>
            <Select
              label="Difficulty"
              value={genForm.difficulty}
              onChange={(e) => setGenForm({ ...genForm, difficulty: e.target.value })}
            >
              <option value="beginner">Beginner</option>
              <option value="club">Club</option>
              <option value="academy">Academy</option>
              <option value="professional">Professional</option>
            </Select>
            <Select
              label="Questions"
              value={genForm.num_questions}
              onChange={(e) => setGenForm({ ...genForm, num_questions: e.target.value })}
            >
              {[3, 5, 7, 10].map((n) => (
                <option key={n} value={n}>
                  {n} Questions
                </option>
              ))}
            </Select>
          </div>
          <Button type="submit" loading={generateMutation.isPending}>
            Generate Quiz
          </Button>
        </form>
      </Card>

      {/* Active Quiz Runner */}
      {activeQuiz && (
        <Card className="space-y-5 border-emerald-500/30">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-white">{activeQuiz.title}</h2>
              <p className="text-xs text-slate-400">
                {activeQuiz.category} · {activeQuiz.difficulty}
              </p>
            </div>
            <Button variant="ghost" size="sm" onClick={() => setActiveQuiz(null)}>
              Close
            </Button>
          </div>

          {!attemptResult ? (
            <form onSubmit={handleSubmit} className="space-y-5">
              {submitMutation.isError && (
                <ErrorBanner message={extractErrorMessage(submitMutation.error)} />
              )}
              {activeQuiz.questions.map((q, qIdx) => (
                <div
                  key={q.id}
                  className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3"
                >
                  <p className="text-sm font-semibold text-white">
                    {qIdx + 1}. {q.question}
                  </p>
                  <div className="space-y-2">
                    {q.options.map((opt, optIdx) => (
                      <label
                        key={optIdx}
                        className={`flex items-center gap-3 rounded-xl border px-3 py-2 text-xs cursor-pointer transition ${
                          answers[qIdx] === optIdx
                            ? "border-emerald-500 bg-emerald-500/15 text-white"
                            : "border-slate-800 bg-slate-900/60 text-slate-300 hover:border-slate-700"
                        }`}
                      >
                        <input
                          type="radio"
                          name={`q-${qIdx}`}
                          required
                          checked={answers[qIdx] === optIdx}
                          onChange={() => setAnswers((prev) => ({ ...prev, [qIdx]: optIdx }))}
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </div>
                </div>
              ))}
              <Button type="submit" loading={submitMutation.isPending}>
                Submit Quiz Answers
              </Button>
            </form>
          ) : (
            <div className="space-y-4">
              <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 flex items-center justify-between">
                <div>
                  <p className="text-base font-bold text-white">
                    Score: {attemptResult.score} / {attemptResult.total_questions} (
                    {attemptResult.percentage}%)
                  </p>
                  <p className="text-xs text-emerald-300">Review explanations below</p>
                </div>
                <Award className="h-8 w-8 text-emerald-400" />
              </div>

              {attemptResult.review.map((item, idx) => (
                <div
                  key={item.id}
                  className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs"
                >
                  <div className="flex items-start gap-2">
                    {item.is_correct ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                    ) : (
                      <XCircle className="h-4 w-4 text-rose-400 shrink-0 mt-0.5" />
                    )}
                    <p className="text-sm font-semibold text-white">
                      {idx + 1}. {item.question}
                    </p>
                  </div>
                  <p className="text-slate-300">
                    Your answer:{" "}
                    <span className={item.is_correct ? "text-emerald-300" : "text-rose-300"}>
                      {item.options[item.selected_index]}
                    </span>
                    {!item.is_correct && (
                      <>
                        {" "}
                        · Correct:{" "}
                        <span className="text-emerald-300">
                          {item.options[item.correct_index]}
                        </span>
                      </>
                    )}
                  </p>
                  <p className="text-slate-400 leading-relaxed">{item.explanation}</p>
                  {item.source_title && (
                    <Badge tone="slate">Source: {item.source_title}</Badge>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      {/* Available Quizzes & Attempts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="space-y-3">
          <h2 className="text-base font-semibold text-white">Available Quizzes</h2>
          {quizzes.length === 0 ? (
            <p className="text-sm text-slate-400">No quizzes available yet.</p>
          ) : (
            quizzes.map((q) => (
              <div
                key={q.id}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/80 p-3"
              >
                <div>
                  <p className="text-sm font-semibold text-white">{q.title}</p>
                  <div className="mt-1 flex gap-1.5">
                    <Badge tone="emerald">{q.category}</Badge>
                    <Badge tone="slate">{q.difficulty}</Badge>
                    <Badge tone="slate">{q.questions.length} Qs</Badge>
                  </div>
                </div>
                <Button size="sm" onClick={() => startQuiz(q)}>
                  Start
                </Button>
              </div>
            ))
          )}
        </Card>

        <Card className="space-y-3">
          <h2 className="text-base font-semibold text-white">Recent Attempts</h2>
          {attempts.length === 0 ? (
            <p className="text-sm text-slate-400">You have not completed any quizzes yet.</p>
          ) : (
            attempts.map((a) => (
              <div
                key={a.id}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-xs"
              >
                <div>
                  <p className="font-semibold text-white">{a.quiz_title}</p>
                  <p className="text-slate-400">{a.category}</p>
                </div>
                <Badge tone="emerald">
                  {a.score}/{a.total_questions}
                </Badge>
              </div>
            ))
          )}
        </Card>
      </div>
    </div>
  );
}

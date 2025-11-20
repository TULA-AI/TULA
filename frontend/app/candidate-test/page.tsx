"use client";

import { useState, useEffect } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { motion } from "framer-motion";
import { Loader2 } from "lucide-react";

export default function CandidateTestPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [question, setQuestion] = useState<string | null>(null);
  const [questionId, setQuestionId] = useState<string | null>(null);
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [testCompleted, setTestCompleted] = useState(false);

  const API_BASE = "http://localhost:7000";

  // Request a new test session on load
  useEffect(() => {
    const startSession = async () => {
      setLoading(true);
      try {
        // FIX 1: Correct payload for FastAPI model
        const res = await fetch(`${API_BASE}/test/create`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            candidate_email: "test@example.com",
            job_id: "job123",
            duration_minutes: 30
          })
        });

        const data = await res.json();
        setSessionId(data.session_id);

        // Fetch first question
        const q = await fetch(`${API_BASE}/test/${data.session_id}/next`);
        const qData = await q.json();

        // FIX 2: Use backend fields (text + question_id)
        setQuestion(qData.text);
        setQuestionId(qData.question_id);

      } catch (err) {
        console.error("Error starting test session", err);
      }
      setLoading(false);
    };

    startSession();
  }, []);

  const submitAnswer = async () => {
    if (!answer.trim() || !sessionId || !questionId) return;

    setLoading(true);
    try {
      // FIX 3: Send question_id along with answer
      await fetch(`${API_BASE}/test/${sessionId}/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question_id: questionId,
          answer
        })
      });

      // Get next question
      const q = await fetch(`${API_BASE}/test/${sessionId}/next`);

      if (q.status === 404) {
        setTestCompleted(true);
        setQuestion(null);
        return;
      }

      const qData = await q.json();

      // Next question fields
      setQuestion(qData.text);
      setQuestionId(qData.question_id);

    } catch (err) {
      console.error("Error submitting answer", err);
    }

    setAnswer("");
    setLoading(false);
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-xl"
      >
        <Card className="shadow-xl border-2 rounded-2xl p-6">
          <CardContent>

            <h1 className="text-2xl font-bold mb-4 text-center">
              Candidate Adaptive Test
            </h1>

            {!sessionId || loading ? (
              <div className="flex justify-center p-6">
                <Loader2 className="animate-spin w-8 h-8" />
              </div>
            ) : testCompleted ? (
              <div className="text-center py-10">
                <h2 className="text-xl font-semibold">🎉 Test Completed!</h2>
                <p className="text-gray-600 mt-2">
                  Thank you for your responses. You may now close this window.
                </p>
              </div>
            ) : (
              <>
                <motion.div
                  key={question}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.3 }}
                  className="p-4 bg-white border rounded-xl shadow-sm mb-4"
                >
                  <p className="font-medium text-gray-800">{question}</p>
                </motion.div>

                <Input
                  placeholder="Type your answer..."
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  className="mb-4"
                />

                <Button
                  onClick={submitAnswer}
                  disabled={loading}
                  className="w-full"
                >
                  {loading ? (
                    <Loader2 className="animate-spin w-5 h-5" />
                  ) : (
                    "Submit Answer"
                  )}
                </Button>
              </>
            )}
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}

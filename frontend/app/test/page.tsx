"use client";

import { useState, useEffect, useRef } from "react";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { motion } from "framer-motion";
import { Loader2, Clipboard, Link as LinkIcon } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:7000";

/* ========================= Candidate Access ========================= */
function CandidateAccess({ onStart, setTab }: { onStart: (sessionId: string, expiresAt: string) => void; setTab: (v: string) => void }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const startTest = async () => {
    setError(null);
    if (!token) {
      setError("Please enter your token.");
      return;
    }
    if (!resumeFile) {
      setError("Please upload your resume (PDF).");
      return;
    }
    if (resumeFile.type !== "application/pdf") {
      setError("Please upload a PDF resume.");
      return;
    }

    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/test/start?token=${encodeURIComponent(token)}`);
      if (!res.ok) {
        const errorData = await res.json();
        throw new Error(errorData.detail || "Invalid token or server error.");
      }
      const data = await res.json();
      const sessionId = data.session_id;
      const expiresAt = data.expires_at;

      const form = new FormData();
      form.append("resume", resumeFile);
      form.append("name", name);
      form.append("email", email);

      const up = await fetch(`${API_BASE}/test/${sessionId}/upload-resume`, {
        method: "POST",
        body: form
      });

      if (!up.ok) {
        const errorData = await up.json();
        throw new Error(errorData.detail || "Failed to upload resume or server error.");
      }

      onStart(sessionId, expiresAt);
      setTab("test");
    } catch (err: any) {
      console.error(err);
      setError(err.message || "An unexpected error occurred.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 max-w-xl mx-auto">
      <Card>
        <CardContent className="p-6">
          <h2 className="text-xl font-bold mb-4">Candidate Login</h2>
          <Input placeholder="Full Name" className="mb-3" value={name} onChange={(e) => setName(e.target.value)} />
          <Input placeholder="Email" className="mb-3" value={email} onChange={(e) => setEmail(e.target.value)} />
          <Input placeholder="Token" className="mb-3" value={token} onChange={(e) => setToken(e.target.value)} />
          <input
            type="file"
            accept="application/pdf"
            className="mb-4"
            onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
          />
          <Button className="w-full" disabled={loading} onClick={startTest}>
            {loading ? <Loader2 className="animate-spin" /> : "Start Test"}
          </Button>
          {error && (
            <Alert variant="destructive" className="mt-4">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

/* ========================= Candidate Test ========================= */
function CandidateTest({ sessionId, expiresAt }: { sessionId: string | null; expiresAt: string | null }) {
  const [question, setQuestion] = useState<string | null>(null);
  const [questionId, setQuestionId] = useState<string | null>(null);
  const [answer, setAnswer] = useState("");
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [timeLeft, setTimeLeft] = useState(0);

  const [webcamStream, setWebcamStream] = useState<MediaStream | null>(null);
  const [screenStream, setScreenStream] = useState<MediaStream | null>(null);
  const [webcamActive, setWebcamActive] = useState(false);
  const [screenActive, setScreenActive] = useState(false);
  const [proctoringEnabled, setProctoringEnabled] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const startProctoring = async () => {
    setError(null);
    try {
      const webcam = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      setWebcamStream(webcam);
      setWebcamActive(true);
      const screen = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
      setScreenStream(screen);
      setScreenActive(true);
      setProctoringEnabled(true);
      console.log("Proctoring started.");
    } catch (err: any) {
      console.error("Error starting proctoring:", err);
      setError("Failed to start proctoring. Please grant permissions.");
    }
  };

  const stopProctoring = () => {
    webcamStream?.getTracks().forEach(track => track.stop());
    screenStream?.getTracks().forEach(track => track.stop());
    setWebcamStream(null);
    setScreenStream(null);
    setWebcamActive(false);
    setScreenActive(false);
    setProctoringEnabled(false);
    console.log("Proctoring stopped.");
  };

  const submitAnswer = async () => {
    if (!sessionId || !questionId) {
      setError("Session or question ID is missing.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/test/${sessionId}/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: questionId, answer }),
      });
      if (!res.ok) throw new Error("Failed to submit answer");
      
      const q = await fetch(`${API_BASE}/test/${sessionId}/next`);
      if (q.status === 404) {
        const comp = await fetch(`${API_BASE}/test/${sessionId}/complete`, { method: "POST" });
        if (comp.ok) setReport(await comp.json());
        setDone(true);
      } else {
        const data = await q.json();
        setQuestion(data.text);
        setQuestionId(data.question_id);
        setAnswer("");
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };
  
  useEffect(() => {
    return () => stopProctoring();
  }, []);

  useEffect(() => {
    if (!sessionId || !expiresAt) return;
    const calculateTimeLeft = () => {
      const now = new Date().getTime();
      const expirationTime = new Date(expiresAt).getTime();
      const remaining = expirationTime - now;
      setTimeLeft(Math.max(0, remaining));
      if (remaining <= 0 && !done) {
        const compTest = async () => {
          setLoading(true);
          try {
            const comp = await fetch(`${API_BASE}/test/${sessionId}/complete`, { method: "POST" });
            if (comp.ok) setReport(await comp.json());
            setDone(true);
          } catch (err: any) {
            console.error("Failed to auto-complete test on timer expiration", err);
          } finally {
            setLoading(false);
          }
        };
        compTest();
      }
    };
    calculateTimeLeft();
    const timer = setInterval(calculateTimeLeft, 1000);
    return () => clearInterval(timer);
  }, [sessionId, expiresAt, done]);

  // Effect for proctoring snapshots
  useEffect(() => {
    if (!proctoringEnabled || done) {
      return;
    }

    const captureAndUpload = async (stream: MediaStream, type: 'webcam' | 'screen') => {
      const canvas = canvasRef.current;
      if (!stream || !stream.active || !canvas) return;

      const videoTrack = stream.getVideoTracks()[0];
      if (!videoTrack) return;
      
      const imageCapture = new ImageCapture(videoTrack);
      const bitmap = await imageCapture.grabFrame();
      
      const context = canvas.getContext('2d');
      if (!context) return;
      
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      context.drawImage(bitmap, 0, 0);

      canvas.toBlob(async (blob) => {
        if (!blob) return;
        const formData = new FormData();
        const filename = `proctoring-${sessionId}-${type}-${Date.now()}.jpeg`;
        formData.append("snapshot", blob, filename);

        try {
          await fetch(`${API_BASE}/test/${sessionId}/proctoring-upload`, {
            method: "POST",
            body: formData,
          });
        } catch (uploadError) {
          console.error(`Error uploading ${type} snapshot:`, uploadError);
        }
      }, "image/jpeg", 0.7);
    };

    const interval = setInterval(() => {
      if (webcamStream) captureAndUpload(webcamStream, 'webcam');
      if (screenStream) captureAndUpload(screenStream, 'screen');
    }, 15000); // Every 15 seconds

    return () => clearInterval(interval);
  }, [proctoringEnabled, webcamStream, screenStream, canvasRef, sessionId, done]);

  useEffect(() => {
    if (!sessionId) return;

    const initialLoad = async () => {
      setError(null);
      setLoading(true);
      try {
        // Ensure proctoring is started before loading the first question
        if (!proctoringEnabled) {
          await startProctoring();
        }

        const q = await fetch(`${API_BASE}/test/${sessionId}/next`);
        if (q.status === 404) {
          const comp = await fetch(`${API_BASE}/test/${sessionId}/complete`, { method: "POST" });
          if (comp.ok) setReport(await comp.json());
          setDone(true);
          return;
        }
        const data = await q.json();
        setQuestion(data.text);
        setQuestionId(data.question_id);
      } catch (err: any) {
        console.error(err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    
    initialLoad();
  }, [sessionId]);

  if (!sessionId) {
    return <p className="text-center mt-8">Enter token to begin test.</p>;
  }

  if (done) {
    return (
      <div className="p-6 max-w-xl mx-auto">
        <Card>
          <CardContent className="p-6">
            <h3 className="text-xl font-bold mb-2">🎉 Test Completed</h3>
            {report ? (
              <div>
                <p><strong>Candidate:</strong> {report.candidate_name || report.candidate_email}</p>
                <p><strong>Job ID:</strong> {report.job_id}</p>
                <p><strong>Completed At:</strong> {report.completed_at}</p>
                {report.parser_output && (
                  <div className="mt-3 p-2 border rounded bg-gray-50">
                    <h4 className="font-semibold text-sm">Pre-screening Analysis</h4>
                    <p className={`text-sm font-medium ${report.parser_output.basic_requirements_met ? 'text-green-600' : 'text-red-600'}`}>
                      Basic Requirements Met: {report.parser_output.basic_requirements_met ? "Yes" : "No"}
                    </p>
                    <p className="text-xs text-gray-700 mt-1">
                      <strong>Analysis:</strong> {report.parser_output.requirements_analysis}
                    </p>
                  </div>
                )}
                <div className="mt-3">
                  <h4 className="font-semibold">Skills Tested</h4>
                  <pre className="whitespace-pre-wrap text-sm">{JSON.stringify(report.skills_tested, null, 2)}</pre>
                </div>
                {report.difficulty_path && report.questions_asked && (
                  <div className="mt-3">
                    <h4 className="font-semibold">Question Flow:</h4>
                    <div className="flex flex-wrap gap-2 mt-1">
                      {report.difficulty_path.map((diff: string, index: number) => (
                        <span 
                          key={index} 
                          className={`px-2 py-1 text-xs rounded-full ${
                            diff === 'easy' ? 'bg-green-100 text-green-800' :
                            diff === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                            'bg-red-100 text-red-800'
                          }`}
                        >
                          {diff.charAt(0).toUpperCase() + diff.slice(1)}
                        </span>
                      ))}
                    </div>
                    <ol className="list-decimal list-inside mt-2 text-sm">
                      {report.questions_asked.map((q_obj: any, index: number) => (
                        <li key={index}>({q_obj.difficulty}) {q_obj.question}</li>
                      ))}
                    </ol>
                  </div>
                )}
                <div className="mt-3">
                  <h4 className="font-semibold">Score Report:</h4>
                  <div className="mt-2 space-y-1 max-h-96 overflow-y-auto border rounded p-2 bg-gray-50">
                    {report.score_report?.map((q: any, idx: number) => {
                      let evalObj = null;
                      try {
                        evalObj = typeof q.evaluation === "string" ? JSON.parse(q.evaluation.replace(/```json|```/g, '')) : q.evaluation;
                      } catch (e) {
                        console.error("Failed to parse evaluation JSON:", e);
                        evalObj = { correctness: "N/A", reasoning: "N/A", explanation: "Error parsing evaluation." };
                      }
                      return (
                        <div key={idx} className="p-2 border-b last:border-b-0 rounded">
                          <p className="font-medium">Question {idx+1} ({q.question.difficulty}): {q.question.question}</p>
                          <p className="text-sm text-gray-700"><strong>Answer:</strong> {typeof q.answer === "string" ? q.answer : q.answer?.answer || "-"}</p>
                          {evalObj ? (
                            <div className="mt-2 text-sm">
                              <p><strong>Evaluation:</strong></p>
                              <div className="flex gap-4 mb-1">
                                <span className={typeof evalObj.correctness === 'number' && evalObj.correctness >= 3 ? "text-green-600 font-semibold" : "text-red-600 font-semibold"}>Correctness: {evalObj.correctness}</span>
                                <span className={typeof evalObj.reasoning === 'number' && evalObj.reasoning >= 3 ? "text-green-600 font-semibold" : "text-red-600 font-semibold"}>Reasoning: {evalObj.reasoning}</span>
                              </div>
                              <p className="text-xs text-gray-600 mt-1">{evalObj.explanation}</p>
                            </div>
                          ) : <p className="text-xs text-gray-500">No evaluation available.</p>}
                        </div>
                      )
                    })}
                  </div>
                </div>
              </div>
            ) : (
              <p>No report available.</p>
            )}
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-xl mx-auto">
      <Card>
        <CardContent className="p-6">
          <div className="text-right text-lg font-bold mb-4">
            Time Left: {Math.floor(timeLeft / 60000).toString().padStart(2, '0')}:{(Math.floor(timeLeft / 1000) % 60).toString().padStart(2, '0')}
          </div>
          <div className="flex justify-between items-center text-sm mb-4">
            <span>Webcam: {webcamActive ? <span className="text-green-500">Active</span> : <span className="text-red-500">Inactive</span>}</span>
            <span>Screen: {screenActive ? <span className="text-green-500">Active</span> : <span className="text-red-500">Inactive</span>}</span>
          </div>
          <canvas ref={canvasRef} style={{ display: 'none' }} />
          <motion.div className="p-4 border rounded-xl mb-4 bg-white shadow-sm">
            {loading ? <p>Loading...</p> : question ?? "No question loaded"}
          </motion.div>
          <Input value={answer} onChange={(e) => setAnswer(e.target.value)} className="mb-3" disabled={timeLeft <= 0 || done} />
          <Button className="w-full" disabled={loading || timeLeft <= 0 || done} onClick={submitAnswer}>
            {loading ? <Loader2 className="animate-spin" /> : "Submit"}
          </Button>
          {error && (
            <Alert variant="destructive" className="mt-4">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

/* ========================= HR Dashboard ========================= */
function HrDashboard() {
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [inviteInfo, setInviteInfo] = useState<{ token?: string; test_link?: string } | null>(null);
  const [authenticated, setAuthenticated] = useState(false);
  const [username, setUsername] = useState("");
  const [passwordInput, setPasswordInput] = useState("");
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const authenticate = async () => {
    setError(null);
    setLoading(true);
    try {
      const formData = new URLSearchParams();
      formData.append('username', username);
      formData.append('password', passwordInput);
      const res = await fetch(`${API_BASE}/auth/token`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: formData,
      });
      if (!res.ok) {
        const errorData = await res.json();
        throw new Error(errorData.detail || "Authentication failed.");
      }
      const data = await res.json();
      setAccessToken(data.access_token);
      setAuthenticated(true);
    } catch (err: any) {
      console.error(err);
      setError(err.message || "An error occurred during login.");
      setAccessToken(null);
      setAuthenticated(false);
    } finally {
      setLoading(false);
    }
  };

  const createInvite = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/test/create`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          "Authorization": `Bearer ${accessToken}`
        },
        body: JSON.stringify({
          candidate_name: "John Doe",
          candidate_email: "candidate@example.com",
          job_id: "JOB123",
          job_description: "Data Scientist position requiring skills in Python, ML, and Data Analysis.",
          duration_minutes: 30
        })
      });
      if (!res.ok) {
        const errorData = await res.json();
        throw new Error(errorData.detail || "Failed to create invite.");
      }
      const data = await res.json();
      setInviteInfo({ token: data.token, test_link: data.test_link });
    } catch (err: any) {
      console.error(err);
      setError(err.message || "An unexpected error occurred while creating invite.");
    }
    finally {
      setLoading(false);
    }
  };

  const copyToken = async () => {
    if (!inviteInfo?.token) return;
    await navigator.clipboard.writeText(inviteInfo.token);
    console.log("Token copied to clipboard.");
  };

  const copyLink = async () => {
    if (!inviteInfo?.test_link) return;
    await navigator.clipboard.writeText(inviteInfo.test_link);
    console.log("Link copied to clipboard.");
  };

  const loadResults = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/test/results`, {
        headers: {
          "Authorization": `Bearer ${accessToken}`
        }
      });
      if (!res.ok) {
        const errorData = await res.json();
        throw new Error(errorData.detail || "Failed to fetch results.");
      }
      const data = await res.json();
      setResults(data || []);
    } catch (err: any) {
      console.error(err);
      setError(err.message || "An unexpected error occurred while loading results.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { if (authenticated) loadResults(); }, [authenticated]);

  if (!authenticated) {
    return (
      <div className="p-6 max-w-md mx-auto">
        <Card>
          <CardContent className="p-6">
            <h2 className="text-xl font-bold mb-4">HR Login</h2>
            <Input 
              type="text" 
              placeholder="Username" 
              value={username} 
              onChange={(e) => setUsername(e.target.value)} 
              className="mb-3"
            />
            <Input 
              type="password" 
              placeholder="Password" 
              value={passwordInput} 
              onChange={(e) => setPasswordInput(e.target.value)} 
              className="mb-3"
            />
            <Button className="w-full" onClick={authenticate} disabled={loading}>
              {loading ? <Loader2 className="animate-spin" /> : "Login"}
            </Button>
            {error && (
              <Alert variant="destructive" className="mt-4">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
      <Card>
        <CardContent className="p-6">
          <h2 className="text-xl font-bold mb-4">HR Dashboard</h2>
          <div className="flex gap-2 mb-4">
            <Button onClick={createInvite} disabled={loading}>Create Candidate Invite</Button>
            <Button onClick={loadResults} variant="outline" disabled={loading}>Refresh Results</Button>
          </div>
          {inviteInfo && (
            <div className="mt-2 p-3 border rounded flex flex-col gap-2">
              <p><strong>Invite Token:</strong> {inviteInfo.token}</p>
              <p className="break-words"><strong>Test Link:</strong> {inviteInfo.test_link}</p>
              <div className="flex gap-2">
                <Button size="sm" onClick={copyToken}><Clipboard className="mr-1" />Copy Token</Button>
                <Button size="sm" onClick={copyLink}><LinkIcon className="mr-1" />Copy Link</Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
      <div className="space-y-4">
        {results.length === 0 && <p>No results yet.</p>}
        {results.map((r) => (
          <Card key={r.session_id}>
            <CardContent className="p-4 space-y-2">
              <h4 className="font-semibold text-lg">Candidate: {r.candidate_name || "-"}</h4>
              <p><strong>Email:</strong> {r.candidate_email || "-"}</p>
              <p><strong>Job ID:</strong> {r.job_id}</p>
              <p><strong>Completed At:</strong> {r.completed_at || "-"}</p>
              {r.parser_output && (
                <div className="mt-2 p-2 border rounded bg-gray-50">
                  <h5 className="font-semibold text-sm">Pre-screening Analysis</h5>
                  <p className={`text-sm font-medium ${r.parser_output.basic_requirements_met ? 'text-green-600' : 'text-red-600'}`}>
                    Basic Requirements Met: {r.parser_output.basic_requirements_met ? "Yes" : "No"}
                  </p>
                  <p className="text-xs text-gray-700 mt-1">
                    <strong>Analysis:</strong> {r.parser_output.requirements_analysis}
                  </p>
                </div>
              )}
              <div>
                <strong>Skills Tested:</strong> <span className="flex flex-wrap gap-2 mt-1">
                  {r.skills_tested?.map((skill: string) => (
                    <span key={skill} className="px-2 py-1 bg-blue-100 text-blue-800 rounded-full text-xs">{skill}</span>
                  ))}
                </span>
              </div>
              {r.difficulty_path && r.questions_asked && (
                <div className="mt-3">
                  <h4 className="font-semibold">Question Flow:</h4>
                  <div className="flex flex-wrap gap-2 mt-1">
                    {r.difficulty_path.map((diff: string, index: number) => (
                      <span 
                        key={index} 
                        className={`px-2 py-1 text-xs rounded-full ${
                          diff === 'easy' ? 'bg-green-100 text-green-800' :
                          diff === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                          'bg-red-100 text-red-800'
                        }`}
                      >
                        {diff.charAt(0).toUpperCase() + diff.slice(1)}
                      </span>
                    ))}
                  </div>
                  <ol className="list-decimal list-inside mt-2 text-sm">
                    {r.questions_asked.map((q_obj: any, index: number) => (
                      <li key={index}>({q_obj.difficulty}) {q_obj.question}</li>
                    ))}
                  </ol>
                </div>
              )}
              <div>
                <strong>Score Report:</strong>
                <div className="mt-2 space-y-1 max-h-64 overflow-y-auto border rounded p-2 bg-gray-50">
                  {r.score_report?.map((q: any, idx: number) => {
                    let evalObj = null;
                    try {
                      evalObj = typeof q.evaluation === "string" ? JSON.parse(q.evaluation.replace(/```json|```/g, '')) : q.evaluation;
                    } catch (e) {
                      console.error("Failed to parse evaluation JSON:", e);
                      evalObj = { correctness: "N/A", reasoning: "N/A", explanation: "Error parsing evaluation." };
                    }
                    return (
                      <div key={idx} className="p-2 border-b last:border-b-0 rounded">
                        <p className="font-medium">Question {idx+1} ({q.question.difficulty}): {q.question.question}</p>
                        <p className="text-sm text-gray-700"><strong>Answer:</strong> {typeof q.answer === "string" ? q.answer : q.answer?.answer || "-"}</p>
                        {evalObj ? (
                          <div className="mt-2 text-sm">
                            <p><strong>Evaluation:</strong></p>
                            <div className="flex gap-4 mb-1">
                              <span className={typeof evalObj.correctness === 'number' && evalObj.correctness >= 3 ? "text-green-600 font-semibold" : "text-red-600 font-semibold"}>Correctness: {evalObj.correctness}</span>
                              <span className={typeof evalObj.reasoning === 'number' && evalObj.reasoning >= 3 ? "text-green-600 font-semibold" : "text-red-600 font-semibold"}>Reasoning: {evalObj.reasoning}</span>
                            </div>
                            <p className="text-xs text-gray-600 mt-1">{evalObj.explanation}</p>
                          </div>
                        ) : <p className="text-xs text-gray-500">No evaluation available.</p>}
                      </div>
                    )
                  })}
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}


/* ========================= ROOT PAGE ========================= */
export default function Page() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [expiresAt, setExpiresAt] = useState<string | null>(null);
  const [tab, setTab] = useState<string>("access");

  const handleStart = (sId: string, expAt: string) => {
    setSessionId(sId);
    setExpiresAt(expAt);
  };

  return (
    <div className="min-h-screen bg-gray-50 p-10">
      <Tabs value={tab} onValueChange={(v) => setTab(v)} className="max-w-4xl mx-auto">
        <TabsList className="grid grid-cols-3 w-full">
          <TabsTrigger value="access">Candidate Access</TabsTrigger>
          <TabsTrigger value="test">Test</TabsTrigger>
          <TabsTrigger value="hr">HR Admin</TabsTrigger>
        </TabsList>

        <TabsContent value="access">
          <CandidateAccess onStart={handleStart} setTab={setTab} />
        </TabsContent>

        <TabsContent value="test">
          <CandidateTest sessionId={sessionId} expiresAt={expiresAt} />
        </TabsContent>

        <TabsContent value="hr">
          <HrDashboard />
        </TabsContent>
      </Tabs>
    </div>
  );
}
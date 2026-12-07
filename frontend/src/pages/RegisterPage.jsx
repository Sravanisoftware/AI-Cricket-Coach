import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Trophy } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { Button, Card, ErrorBanner, Input, Select } from "../components/ui/UI";
import { useAuth } from "../context/AuthContext";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "player",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await register(form);
      navigate("/profile");
    } catch (err) {
      setError(extractErrorMessage(err, "Registration failed."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-500 text-slate-950 shadow-lg shadow-emerald-500/20">
            <Trophy className="h-6 w-6" />
          </div>
          <h1 className="text-2xl font-bold text-white">Create Your Coaching Account</h1>
          <p className="text-sm text-slate-400">
            Start tracking sessions and training with RAG-grounded Gemini coaching.
          </p>
        </div>

        <Card>
          <form onSubmit={handleSubmit} className="space-y-4">
            <ErrorBanner message={error} />
            <Input
              label="Full Name"
              required
              minLength={2}
              placeholder="e.g. Aarav Sharma"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            />
            <Input
              label="Email"
              type="email"
              required
              placeholder="aarav@cricketclub.com"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
            <Input
              label="Password (min 8 chars)"
              type="password"
              required
              minLength={8}
              placeholder="••••••••"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
            />
            <Select
              label="Account Role"
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
            >
              <option value="player">Player</option>
              <option value="coach">Coach (can upload coaching manuals)</option>
            </Select>
            <Button type="submit" loading={submitting} className="w-full">
              Create Account
            </Button>
          </form>
        </Card>

        <p className="text-center text-sm text-slate-400">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-emerald-400 hover:text-emerald-300">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}

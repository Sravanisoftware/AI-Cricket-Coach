import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2 } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { profileApi } from "../api/endpoints";
import { Button, Card, ErrorBanner, Input, Select, Textarea } from "../components/ui/UI";
import {
  AGE_GROUPS,
  BATTING_STYLES,
  EXPERIENCE_LEVELS,
  PLAYING_ROLES,
} from "../utils/constants";

export default function ProfilePage() {
  const queryClient = useQueryClient();
  const { data: profile, isLoading } = useQuery({
    queryKey: ["profile"],
    queryFn: profileApi.get,
  });

  const [form, setForm] = useState({
    playing_role: "all_rounder",
    batting_style: "right_hand",
    bowling_style: "right_arm_medium",
    experience_level: "club",
    age_group: "adult",
    injury_notes: "",
    primary_goals: "",
  });
  const [savedBanner, setSavedBanner] = useState(false);

  useEffect(() => {
    if (profile) {
      setForm({
        playing_role: profile.playing_role || "all_rounder",
        batting_style: profile.batting_style || "right_hand",
        bowling_style: profile.bowling_style || "right_arm_medium",
        experience_level: profile.experience_level || "club",
        age_group: profile.age_group || "adult",
        injury_notes: profile.injury_notes || "",
        primary_goals: profile.primary_goals || "",
      });
    }
  }, [profile]);

  const mutation = useMutation({
    mutationFn: profileApi.upsert,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      setSavedBanner(true);
      setTimeout(() => setSavedBanner(false), 3000);
    },
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    mutation.mutate({
      ...form,
      injury_notes: form.injury_notes.trim() || null,
      primary_goals: form.primary_goals.trim() || null,
    });
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Player Profile</h1>
        <p className="text-sm text-slate-400">
          Every AI coaching response and training plan adapts automatically to your profile.
        </p>
      </div>

      <Card>
        {isLoading ? (
          <p className="text-sm text-slate-400">Loading profile...</p>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {mutation.isError && <ErrorBanner message={extractErrorMessage(mutation.error)} />}
            {savedBanner && (
              <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-300">
                <CheckCircle2 className="h-4 w-4" />
                Player profile updated.
              </div>
            )}

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Select
                label="Playing Role"
                value={form.playing_role}
                onChange={(e) => setForm({ ...form, playing_role: e.target.value })}
              >
                {PLAYING_ROLES.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </Select>

              <Select
                label="Batting Hand"
                value={form.batting_style}
                onChange={(e) => setForm({ ...form, batting_style: e.target.value })}
              >
                {BATTING_STYLES.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </Select>

              <Input
                label="Bowling Style"
                placeholder="e.g. right_arm_fast_medium, left_arm_orthodox"
                value={form.bowling_style}
                onChange={(e) => setForm({ ...form, bowling_style: e.target.value })}
              />

              <Select
                label="Experience Level"
                value={form.experience_level}
                onChange={(e) => setForm({ ...form, experience_level: e.target.value })}
              >
                {EXPERIENCE_LEVELS.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </Select>

              <Select
                label="Age Group"
                value={form.age_group}
                onChange={(e) => setForm({ ...form, age_group: e.target.value })}
              >
                {AGE_GROUPS.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </Select>
            </div>

            <Textarea
              label="Primary Coaching Goals"
              rows={3}
              placeholder="e.g. Stop falling over against inswingers, increase powerplay strike rate to 135+"
              value={form.primary_goals}
              onChange={(e) => setForm({ ...form, primary_goals: e.target.value })}
            />

            <Textarea
              label="Injury Notes & Physical Constraints"
              rows={2}
              placeholder="e.g. Mild right shoulder soreness after long spells; limit max-effort throws."
              value={form.injury_notes}
              onChange={(e) => setForm({ ...form, injury_notes: e.target.value })}
            />

            <Button type="submit" loading={mutation.isPending}>
              Save Profile
            </Button>
          </form>
        )}
      </Card>
    </div>
  );
}

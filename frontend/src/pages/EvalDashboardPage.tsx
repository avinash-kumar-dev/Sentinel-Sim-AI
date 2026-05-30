import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  Legend,
} from "recharts";

const mockMetrics = {
  sentiment_trajectory: 0.72,
  outcome_fidelity: 0.65,
  topic_coverage: 0.58,
  narrative_coherence: 0.81,
  stance_consistency: 0.77,
  hallucination_rate: 0.12,
  quality_score: 0.71,
  gate_passed: true,
};

const sentimentData = [
  { hour: 0, simulated: 0.1, ground_truth: 0.15 },
  { hour: 6, simulated: 0.2, ground_truth: 0.18 },
  { hour: 12, simulated: -0.1, ground_truth: -0.05 },
  { hour: 18, simulated: -0.3, ground_truth: -0.25 },
  { hour: 24, simulated: -0.2, ground_truth: -0.15 },
  { hour: 30, simulated: 0.0, ground_truth: 0.05 },
  { hour: 36, simulated: 0.1, ground_truth: 0.1 },
];

const costData = [
  { stage: "Graph Build", tokens: 55, cost: 0.0 },
  { stage: "Simulation", tokens: 250, cost: 0.0 },
  { stage: "Report", tokens: 40, cost: 0.0 },
  { stage: "Eval", tokens: 16, cost: 0.0 },
];

const metricLabels: Record<string, string> = {
  sentiment_trajectory: "Sentiment Trajectory",
  outcome_fidelity: "Outcome Fidelity",
  topic_coverage: "Topic Coverage",
  narrative_coherence: "Narrative Coherence",
  stance_consistency: "Stance Consistency",
  hallucination_rate: "Hallucination Rate",
};

export function EvalDashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight">Eval Dashboard</h2>
        <p className="text-muted-foreground">
          Backtesting metrics and simulation quality scores.
        </p>
      </div>

      {/* Gate Badge */}
      <div className="flex items-center gap-3">
        <Badge
          className={
            mockMetrics.gate_passed
              ? "bg-green-100 text-green-800 text-sm px-3 py-1"
              : "bg-orange-100 text-orange-800 text-sm px-3 py-1"
          }
        >
          {mockMetrics.gate_passed ? "Verified" : "Flagged for Review"}
        </Badge>
        <span className="text-sm text-muted-foreground">
          Quality Score: {(mockMetrics.quality_score * 100).toFixed(0)}%
        </span>
      </div>

      {/* Score Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        {Object.entries(metricLabels).map(([key, label]) => {
          const value = mockMetrics[key as keyof typeof mockMetrics] as number;
          const color =
            value >= 0.7 ? "bg-green-50 border-green-200" :
            value >= 0.4 ? "bg-yellow-50 border-yellow-200" :
            "bg-red-50 border-red-200";
          const textColor =
            value >= 0.7 ? "text-green-800" :
            value >= 0.4 ? "text-yellow-800" :
            "text-red-800";

          return (
            <Card key={key} className={color}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">{label}</CardTitle>
              </CardHeader>
              <CardContent>
                <div className={`text-3xl font-bold ${textColor}`}>
                  {(value * 100).toFixed(0)}%
                </div>
                <Progress value={value * 100} className="mt-2" />
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Trajectory Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Sentiment Trajectory</CardTitle>
          <CardDescription>Simulated vs Ground Truth</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={sentimentData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="hour" label={{ value: "Hours", position: "insideBottom", offset: -5 }} />
                <YAxis label={{ value: "Sentiment", angle: -90, position: "insideLeft" }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="simulated" stroke="#2563eb" name="Simulated" />
                <Line type="monotone" dataKey="ground_truth" stroke="#16a34a" name="Ground Truth" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      {/* Cost Breakdown */}
      <Card>
        <CardHeader>
          <CardTitle>Cost Breakdown</CardTitle>
          <CardDescription>Token usage by stage</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={costData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="stage" />
                <YAxis label={{ value: "Tokens (K)", angle: -90, position: "insideLeft" }} />
                <Tooltip />
                <Bar dataKey="tokens" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Play, Loader2, Users, Clock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Slider } from "@/components/ui/slider";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";

export function SimulationPage() {
  const navigate = useNavigate();
  const [agentCount, setAgentCount] = useState(12);
  const [rounds, setRounds] = useState(36);
  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentRound, setCurrentRound] = useState(0);
  const [logs, setLogs] = useState<string[]>([]);

  const startSimulation = async () => {
    setRunning(true);
    setProgress(0);
    setCurrentRound(0);
    setLogs(["Starting simulation..."]);

    // Mock simulation loop
    for (let i = 1; i <= rounds; i++) {
      await new Promise((resolve) => setTimeout(resolve, 500));
      setCurrentRound(i);
      setProgress(Math.round((i / rounds) * 100));
      
      // Add mock log entries
      if (i % 3 === 0) {
        const agents = ["Urban Liberal", "Religious Conservative", "PTI Partisan", "Karachi Business", "Diaspora"];
        const actions = ["posted a critical tweet", "shared news article", "commented on policy", "started a thread"];
        const agent = agents[Math.floor(Math.random() * agents.length)];
        const action = actions[Math.floor(Math.random() * actions.length)];
        setLogs((prev) => [...prev.slice(-20), `Round ${i}: ${agent} ${action}`]);
      }
    }

    setLogs((prev) => [...prev, "Simulation complete. Generating report..."]);
    setRunning(false);
  };

  const confidenceScore = Math.min(1.0, (agentCount / 20) * 0.6 + (rounds / 72) * 0.4);

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight">Run Simulation</h2>
        <p className="text-muted-foreground">
          Configure and run the multi-agent social simulation.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Users className="w-5 h-5" />
              Agents
            </CardTitle>
            <CardDescription>Number of synthetic personas</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="text-center text-3xl font-bold">{agentCount}</div>
            <Slider
              value={[agentCount]}
              onValueChange={(v) => setAgentCount(v[0])}
              min={4}
              max={20}
              step={1}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Clock className="w-5 h-5" />
              Rounds
            </CardTitle>
            <CardDescription>Simulation duration</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="text-center text-3xl font-bold">{rounds}</div>
            <Slider
              value={[rounds]}
              onValueChange={(v) => setRounds(v[0])}
              min={12}
              max={72}
              step={6}
            />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Pre-Simulation Confidence</CardTitle>
          <CardDescription>Based on graph richness and topic coverage</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-3">
            <Badge
              className={
                confidenceScore >= 0.7
                  ? "bg-green-100 text-green-800"
                  : confidenceScore >= 0.4
                  ? "bg-yellow-100 text-yellow-800"
                  : "bg-red-100 text-red-800"
              }
            >
              {confidenceScore >= 0.7
                ? "High Confidence"
                : confidenceScore >= 0.4
                ? "Moderate Confidence"
                : "Low Confidence"}
            </Badge>
            <span className="text-sm text-muted-foreground">
              Score: {(confidenceScore * 100).toFixed(0)}%
            </span>
          </div>
        </CardContent>
      </Card>

      <Button
        onClick={startSimulation}
        disabled={running}
        className="w-full"
        size="lg"
      >
        {running ? (
          <Loader2 className="mr-2 h-5 w-5 animate-spin" />
        ) : (
          <Play className="mr-2 h-5 w-5" />
        )}
        {running ? `Running Round ${currentRound}/${rounds}` : "Start Simulation"}
      </Button>

      {running && (
        <div className="space-y-2">
          <Progress value={progress} />
          <p className="text-sm text-muted-foreground text-center">
            {progress}% complete
          </p>
        </div>
      )}

      {logs.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Simulation Log</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-48 overflow-y-auto space-y-1 text-sm font-mono bg-muted p-3 rounded-md">
              {logs.map((log, i) => (
                <div key={i}>{log}</div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {!running && progress === 100 && (
        <div className="flex gap-3">
          <Button onClick={() => navigate("/report")} className="flex-1">
            View Report
          </Button>
          <Button onClick={() => navigate("/eval")} variant="outline" className="flex-1">
            View Eval Scores
          </Button>
        </div>
      )}
    </div>
  );
}

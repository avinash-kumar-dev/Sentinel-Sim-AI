import { useState } from "react";
import { Download, Eye, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const mockReport = `# Simulation Report: Pakistan Budget 2024-25

## Executive Summary
The simulated public reaction to the Pakistan Federal Budget 2024-25 shows initial shock followed by resignation. Social media sentiment peaked negatively at hour 18 after the Finance Minister's press conference, then gradually recovered as specific constituency benefits were highlighted.

## Key Findings

### 1. Dominant Sentiment Arc
- **Hours 0-6**: Confusion and anger over tax increases
- **Hours 6-18**: Peak negativity during opposition protests
- **Hours 18-36**: Gradual acceptance, focus on IMF compliance

### 2. Narrative Clusters
- **IMF conditionalities** dominated discourse (42% of posts)
- **Salary increases for public sector** generated positive pockets (18%)
- **Tax burden on salaried class** was the primary grievance (31%)

### 3. Agent Archetype Reactions
- **Urban Liberals**: Highly critical, demanded progressive taxation
- **Religious Conservatives**: Neutral-to-negative, concerned about subsidy cuts
- **Karachi Business**: Strongly negative, cited inflation impact
- **PTI Partisans**: Coordinated criticism campaign
- **Rural Landlords**: Mildly positive due to agricultural loan relief

## Entity Activity
Key entities in the simulation:
- Finance Minister Ishaq Dar: 23 mentions, mostly critical
- IMF: 41 mentions, tied to austerity framing
- Opposition parties: 38 mentions, coordinated messaging

## Confidence Assessment
Pre-simulation confidence: 72% (moderate)
Post-simulation eval score: 71% (passed quality gate)
`;

const sections = [
  { id: "summary", title: "Executive Summary", content: mockReport.split("## Key Findings")[0] },
  { id: "findings", title: "Key Findings", content: "## Key Findings\n" + mockReport.split("## Key Findings")[1].split("## Entity Activity")[0] },
  { id: "entities", title: "Entity Activity", content: "## Entity Activity\n" + mockReport.split("## Entity Activity")[1].split("## Confidence Assessment")[0] },
  { id: "confidence", title: "Confidence Assessment", content: "## Confidence Assessment\n" + mockReport.split("## Confidence Assessment")[1] },
];

export function ReportPage() {
  const [activeSection, setActiveSection] = useState("summary");

  const downloadMarkdown = () => {
    const blob = new Blob([mockReport], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "sentinelsim-report.md";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Simulation Report</h2>
          <p className="text-muted-foreground">
            Generated analysis of the social simulation run.
          </p>
        </div>
        <Button variant="outline" onClick={downloadMarkdown}>
          <Download className="mr-2 h-4 w-4" />
          Export Markdown
        </Button>
      </div>

      <div className="flex items-center gap-2">
        <Badge variant="secondary">Pakistan Budget 2024-25</Badge>
        <Badge variant="outline">12 agents, 36 rounds</Badge>
        <Badge className="bg-green-100 text-green-800">Quality Score: 71%</Badge>
      </div>

      <div className="grid gap-6 md:grid-cols-4">
        <div className="md:col-span-1 space-y-2">
          {sections.map((section) => (
            <Button
              key={section.id}
              variant={activeSection === section.id ? "default" : "ghost"}
              className="w-full justify-start text-left"
              onClick={() => setActiveSection(section.id)}
            >
              <FileText className="mr-2 h-4 w-4" />
              {section.title}
            </Button>
          ))}
        </div>

        <div className="md:col-span-3">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Eye className="w-5 h-5" />
                {sections.find((s) => s.id === activeSection)?.title}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="prose prose-sm max-w-none dark:prose-invert whitespace-pre-wrap">
                {sections.find((s) => s.id === activeSection)?.content}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

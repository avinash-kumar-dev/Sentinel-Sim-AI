import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Upload, FileText, Globe, LayoutTemplate, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { buildGraph, listTemplates } from "@/lib/api";
import type { GraphBuildResponse, Template } from "@/types";

export function UploadPage() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("paste");
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [templates, setTemplates] = useState<Template[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<GraphBuildResponse | null>(null);
  const [error, setError] = useState("");

  // Load templates on mount
  useState(() => {
    listTemplates().then((r) => setTemplates(r.data));
  });

  const handleBuild = async (formData: FormData) => {
    setLoading(true);
    setError("");
    try {
      const response = await buildGraph(formData);
      setResult(response.data);
    } catch (e: any) {
      setError(e.response?.data?.detail || e.message || "Build failed");
    } finally {
      setLoading(false);
    }
  };

  const handlePasteSubmit = () => {
    const formData = new FormData();
    formData.append("text", text);
    if (selectedTemplate) formData.append("template_id", selectedTemplate);
    handleBuild(formData);
  };

  const handleUrlSubmit = () => {
    const formData = new FormData();
    formData.append("url", url);
    if (selectedTemplate) formData.append("template_id", selectedTemplate);
    handleBuild(formData);
  };

  const handleTemplateSubmit = () => {
    if (!selectedTemplate) return;
    const formData = new FormData();
    formData.append("template_id", selectedTemplate);
    // Use template default text
    const template = templates.find((t) => t.id === selectedTemplate);
    if (template) {
      formData.append("text", template.description);
    }
    handleBuild(formData);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    if (selectedTemplate) formData.append("template_id", selectedTemplate);
    handleBuild(formData);
  };

  const getConfidenceColor = (entities: number) => {
    if (entities >= 15) return "bg-green-100 text-green-800";
    if (entities >= 8) return "bg-yellow-100 text-yellow-800";
    return "bg-red-100 text-red-800";
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight">Upload Event</h2>
        <p className="text-muted-foreground">
          Provide a Pakistani news article or event to build the knowledge graph.
        </p>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid grid-cols-4 w-full">
          <TabsTrigger value="paste"><FileText className="w-4 h-4 mr-1" /> Paste</TabsTrigger>
          <TabsTrigger value="url"><Globe className="w-4 h-4 mr-1" /> URL</TabsTrigger>
          <TabsTrigger value="template"><LayoutTemplate className="w-4 h-4 mr-1" /> Template</TabsTrigger>
          <TabsTrigger value="file"><Upload className="w-4 h-4 mr-1" /> File</TabsTrigger>
        </TabsList>

        <TabsContent value="paste" className="space-y-4">
          <Textarea
            placeholder="Paste news article text here (Urdu, English, or Roman Urdu)..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={8}
          />
          <Button onClick={handlePasteSubmit} disabled={!text || loading}>
            {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Build Knowledge Graph
          </Button>
        </TabsContent>

        <TabsContent value="url" className="space-y-4">
          <Input
            placeholder="https://www.dawn.com/news/..."
            value={url}
            onChange={(e) => setUrl(e.target.value)}
          />
          <Button onClick={handleUrlSubmit} disabled={!url || loading}>
            {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Fetch & Build
          </Button>
        </TabsContent>

        <TabsContent value="template" className="space-y-4">
          <div className="grid gap-3">
            {templates.map((t) => (
              <Card
                key={t.id}
                className={`cursor-pointer transition-colors ${
                  selectedTemplate === t.id ? "border-primary" : ""
                }`}
                onClick={() => setSelectedTemplate(t.id)}
              >
                <CardHeader className="py-3">
                  <CardTitle className="text-base">{t.name}</CardTitle>
                  <CardDescription>{t.description}</CardDescription>
                </CardHeader>
              </Card>
            ))}
          </div>
          <Button onClick={handleTemplateSubmit} disabled={!selectedTemplate || loading}>
            {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Build from Template
          </Button>
        </TabsContent>

        <TabsContent value="file" className="space-y-4">
          <Input type="file" accept=".txt,.md,.pdf" onChange={handleFileUpload} />
        </TabsContent>
      </Tabs>

      {error && (
        <div className="p-4 rounded-md bg-red-50 text-red-800 text-sm">{error}</div>
      )}

      {result && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              Graph Built
              <Badge className={getConfidenceColor(result.stats.entities)}>
                {result.stats.entities >= 15 ? "High" : result.stats.entities >= 8 ? "Moderate" : "Low"} Confidence
              </Badge>
            </CardTitle>
            <CardDescription>
              {result.entity_count} entities, {result.relation_count} relations, {result.chunk_count} chunks
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-3 gap-4 text-center">
              <div className="p-3 rounded-lg bg-muted">
                <div className="text-2xl font-bold">{result.stats.entities}</div>
                <div className="text-xs text-muted-foreground">Entities</div>
              </div>
              <div className="p-3 rounded-lg bg-muted">
                <div className="text-2xl font-bold">{result.stats.relations}</div>
                <div className="text-xs text-muted-foreground">Relations</div>
              </div>
              <div className="p-3 rounded-lg bg-muted">
                <div className="text-2xl font-bold">{result.chunk_count}</div>
                <div className="text-xs text-muted-foreground">Chunks</div>
              </div>
            </div>
            <Button onClick={() => navigate("/simulate")} className="w-full">
              Proceed to Simulation
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

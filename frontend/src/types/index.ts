export interface GraphBuildResponse {
  status: string;
  doc_id: string;
  stats: { entities: number; relations: number };
  entity_count: number;
  relation_count: number;
  chunk_count: number;
  language_mix: string;
}

export interface Template {
  id: string;
  name: string;
  description: string;
}

export interface SimConfig {
  agent_count: number;
  max_rounds: number;
}

export interface EvalMetrics {
  sentiment_trajectory: number;
  outcome_fidelity: number;
  topic_coverage: number;
  narrative_coherence: number;
  stance_consistency: number;
  hallucination_rate: number;
  quality_score: number;
  gate_passed: boolean;
}

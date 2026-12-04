import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { isUuid } from "@/lib/embed-code";
import { embedInfo } from "@/lib/embed-info";
import { EmbedPanel } from "./embed-panel";

export const metadata: Metadata = { title: "Talk to our AI assistant", robots: { index: false } };

const PROVIDER_LABEL: Record<string, string> = { openai: "OpenAI", google: "Google Gemini", azure: "Azure OpenAI" };

export default async function EmbedPage({ params, searchParams }: PageProps<"/embed/[agent]">) {
  const { agent } = await params;
  const { model } = await searchParams;
  if (!isUuid(agent)) notFound();
  const info = await embedInfo(agent);
  if (!info || info === "error" || !info.enabled) notFound();
  // Opt-in with ?model=1, for demos that compare voice models. Real visitors never see it.
  const badge = model === "1" && info.voice_provider
    ? `Voice: ${PROVIDER_LABEL[info.voice_provider] ?? info.voice_provider}${info.voice_model ? ` · ${info.voice_model}` : ""}`
    : undefined;
  return <EmbedPanel agentId={agent} title={info.business || info.name} voice={info.voice !== false} chat={info.chat !== false} badge={badge} />;
}

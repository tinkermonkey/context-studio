import { createFileRoute } from "@tanstack/react-router";
import { ReviewValuePage } from "@/components/proposals/value/ReviewValuePage";

export const Route = createFileRoute("/app/pipelines/review-value")({
  component: ReviewValuePage,
});

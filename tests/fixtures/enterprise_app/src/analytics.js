import { AnalyticsBrowser } from "@segment/analytics-next";
import { datadogRum } from "@datadog/browser-rum";

export const analytics = AnalyticsBrowser.load({ writeKey: process.env.SEGMENT_KEY });

datadogRum.init({ site: "datadoghq.com", service: "portal" });

export function ping() {
  return fetch("https://api.segment.io/v1/track", { method: "POST" });
}

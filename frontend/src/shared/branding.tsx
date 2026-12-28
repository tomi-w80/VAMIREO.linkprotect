import { useQuery } from "@tanstack/react-query";
import logo from "../../../assets/branding/logo-wide.webp";

type Branding = { name: string; short_name: string; has_logo: boolean; logo_version?: string };
export function useBranding() {
  return useQuery<Branding>({
    queryKey: ["branding"],
    queryFn: async () => {
      const r = await fetch("/api/branding", { cache: "no-store" });
      if (!r.ok) throw new Error("Branding nicht verfügbar");
      return r.json();
    },
    retry: false,
  });
}
export function BrandLogo({ product = false, className = "" }: { product?: boolean; className?: string }) {
  const { data } = useBranding();
  const custom = !product && data?.has_logo;
  return (
    <img
      className={className}
      src={custom ? "/api/branding/logo?v=" + encodeURIComponent(data.logo_version || "1") : logo}
      alt={custom ? data?.name || "Organisationslogo" : "VAMIREO.linkprotect"}
    />
  );
}

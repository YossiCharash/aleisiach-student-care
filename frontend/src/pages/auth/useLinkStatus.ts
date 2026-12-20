import { useQuery } from "@tanstack/react-query";
import type { LinkStatus, LinkStatusResponse } from "@/lib/api/types";
import { queryKeys } from "@/lib/api/queryKeys";

export type LinkCheck = LinkStatus | "checking";

export function useLinkStatus(
  kind: "invitation" | "password-reset",
  token: string,
  check: (token: string) => Promise<LinkStatusResponse>
): LinkCheck {
  const query = useQuery({
    queryKey: queryKeys.linkStatus(kind, token),
    queryFn: () => check(token),
    enabled: token !== "",
    retry: false,
    staleTime: Infinity,
    gcTime: 0,
  });
  if (token === "") {
    return "invalid";
  }
  if (query.isPending) {
    return "checking";
  }
  return query.data?.status ?? "valid";
}

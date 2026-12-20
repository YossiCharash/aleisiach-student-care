import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/Button";

export function LoginLinkButton(): ReactNode {
  return (
    <Button asChild className="w-full">
      <Link to="/login">מעבר לכניסה</Link>
    </Button>
  );
}

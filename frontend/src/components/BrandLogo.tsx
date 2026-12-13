import type { SimpleIcon } from "simple-icons";
import socialPLogo from "../../logo.jpeg";
import {
  siFacebook,
  siInstagram,
  siTiktok,
  siX,
  siYoutube,
} from "simple-icons";

export const SOCIAL_CHANNELS: Array<{ name: string; icon: SimpleIcon }> = [
  { name: "Instagram", icon: siInstagram },
  { name: "YouTube", icon: siYoutube },
  { name: "TikTok", icon: siTiktok },
  { name: "Facebook", icon: siFacebook },
  { name: "X", icon: siX },
];

export function BrandLogo({ icon, className = "" }: { icon: SimpleIcon; className?: string }) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      viewBox="0 0 24 24"
      fill="currentColor"
      focusable="false"
    >
      <path d={icon.path} />
    </svg>
  );
}

export function SocialPLogo({ className = "" }: { className?: string }) {
  return <img className={`socialp-official-logo ${className}`} src={socialPLogo} alt="SocialP" />;
}

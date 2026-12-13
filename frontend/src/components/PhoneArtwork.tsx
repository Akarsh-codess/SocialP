import { motion, useReducedMotion } from "framer-motion";
import {
  Bookmark,
  CalendarDays,
  Check,
  Heart,
  MessageCircle,
  MoreHorizontal,
  Send,
} from "lucide-react";
import { siInstagram } from "simple-icons";
import { BrandLogo, SocialPLogo } from "@/components/BrandLogo";

export function PhoneArtwork() {
  const reduceMotion = useReducedMotion();

  return (
    <div className="phone-art-wrap" aria-label="SocialP creator workflow shown on an iPhone">
      <div className="phone-art-glow" aria-hidden="true" />
      <motion.div
        className="phone-stage"
        animate={reduceMotion ? undefined : { y: [0, -8, 0], rotateZ: [1.1, -0.6, 1.1] }}
        transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
        whileHover={reduceMotion ? undefined : { rotateY: -8, rotateX: 4, scale: 1.025 }}
      >
        <div className="phone-frame">
          <div className="phone-screen">
            <div className="phone-island" />
            <div className="phone-status"><span>9:41</span><span>●●●  ▰</span></div>
            <div className="phone-appbar">
              <SocialPLogo className="phone-brand-logo" /><MoreHorizontal size={18} />
            </div>
            <div className="phone-post-header">
              <span className="phone-avatar">m</span>
              <span><b>mira.makes</b><small>Creator · Copenhagen</small></span>
              <span className="phone-instagram-tag"><BrandLogo icon={siInstagram} /><MoreHorizontal size={15} /></span>
            </div>
            <div className="phone-post-art" role="img" aria-label="Editorial creator post preview">
              <span className="post-art-kicker">A NOTE TO SELF</span>
              <span className="post-art-sun" />
              <span className="post-art-portrait"><i /><b /></span>
              <span className="post-art-leaf post-art-leaf-one" />
              <span className="post-art-leaf post-art-leaf-two" />
              <span className="post-art-title">MAKE SPACE<br />FOR THE GOOD.</span>
              <span className="post-art-mark">MM / 026</span>
            </div>
            <div className="phone-post-actions"><Heart size={18} /><MessageCircle size={18} /><Send size={17} /><Bookmark className="phone-bookmark" size={18} /></div>
            <p className="phone-post-caption"><b>mira.makes</b> A slower morning is still a good start. ☀</p>
            <div className="phone-post-meta">View all 18 comments <span>2 MIN AGO</span></div>
            <div className="phone-planner-card">
              <div className="phone-planner-icon"><CalendarDays size={15} /></div>
              <span><b>Scheduled with SocialP</b><small>Today · 5:30 PM</small></span>
              <Check className="phone-planner-check" size={16} />
            </div>
          </div>
        </div>
      </motion.div>

      <div className="phone-art-caption"><span><span className="phone-caption-live" /> SOCIALP CREATOR WORKSPACE</span><span>PLAN · CREATE · PUBLISH</span></div>
    </div>
  );
}

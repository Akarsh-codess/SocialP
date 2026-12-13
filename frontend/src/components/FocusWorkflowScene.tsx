import { useEffect, useRef } from "react";
import { useReducedMotion } from "framer-motion";
import { CalendarDays, Check, MessageCircle, MoveUpRight } from "lucide-react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { BrandLogo, SOCIAL_CHANNELS, SocialPLogo } from "@/components/BrandLogo";

const FRAGMENTS = [
  { name: "calendar", x: -170, y: -110, rotation: -10 },
  { name: "draft", x: 45, y: -180, rotation: 8 },
  { name: "feedback", x: 230, y: -100, rotation: -8 },
  { name: "channels", x: -130, y: 155, rotation: 10 },
];
const MOBILE_FRAGMENTS = [
  { x: -32, y: 32, rotation: -4 },
  { x: 28, y: -38, rotation: 3 },
  { x: 38, y: 28, rotation: -3 },
  { x: -24, y: -26, rotation: 4 },
];

export function FocusWorkflowScene() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    if (reduceMotion || !sceneRef.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const context = gsap.context(() => {
      const scene = sceneRef.current;
      if (!scene) return;

      const fragments = gsap.utils.toArray<HTMLElement>(".focus-fragment", scene);
      const board = scene.querySelector<HTMLElement>(".focus-board-base");
      const chrome = scene.querySelector<HTMLElement>(".focus-workspace-chrome");
      const matchMedia = gsap.matchMedia(scene);

      const assemble = (desktop: boolean) => {
        const heading = scene.closest(".focus-workflow-section")?.querySelector<HTMLElement>(".focus-workflow-intro h2");
        const timeline = gsap.timeline({
          scrollTrigger: {
            trigger: desktop && heading ? heading : scene,
            start: desktop ? "top 78%" : "top 82%",
            once: true,
            toggleActions: "play none none none",
            invalidateOnRefresh: true,
          },
        });

        timeline.fromTo(board, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.42, ease: "power1.out" }, 0);
        timeline.fromTo(chrome, { autoAlpha: 0, y: 8 }, { autoAlpha: 1, y: 0, duration: 0.32, ease: "power2.out" }, 0.12);
        fragments.forEach((fragment, index) => {
          const initial = desktop ? FRAGMENTS[index] : MOBILE_FRAGMENTS[index];
          timeline.fromTo(
            fragment,
            { x: initial.x, y: initial.y, rotation: initial.rotation, scale: 0.94, autoAlpha: 0.78 },
            { x: 0, y: 0, rotation: 0, scale: 1, autoAlpha: 1, duration: 0.58, ease: "power2.out" },
            0.08 + index * 0.12,
          );
          timeline.to(fragment, { boxShadow: "0 1px 4px rgba(36,36,32,.04)", duration: 0.48, ease: "power1.out" }, 0.08 + index * 0.12);
        });
        return () => timeline.scrollTrigger?.kill();
      };

      matchMedia.add("(min-width: 768px)", () => assemble(true));
      matchMedia.add("(max-width: 767px)", () => assemble(false));

      return () => matchMedia.revert();
    }, sceneRef);

    return () => context.revert();
  }, [reduceMotion]);

  return (
    <div
      ref={sceneRef}
      className={`focus-scene${reduceMotion ? " focus-scene-static" : ""}`}
      role="img"
      aria-label="A content calendar, post draft, collaborator feedback, and channel plan assemble into one SocialP workspace."
    >
      <div className="focus-workspace">
        <div className="focus-board-base" />
        <div className="focus-workspace-chrome">
          <div className="focus-workspace-brand"><SocialPLogo className="focus-brand-logo" /><span>WORKSPACE</span></div>
          <span className="focus-workspace-view">CONTENT DESK <i /> THIS WEEK</span>
          <span className="focus-workspace-action">A CLEARER WEEK <MoveUpRight size={13} /></span>
        </div>

        <article className="focus-fragment focus-fragment-calendar">
          <div className="focus-fragment-heading"><span><CalendarDays size={13} /> WEEKLY PLAN</span><b>01</b></div>
          <div className="focus-calendar-grid">
            {[
              ["MON", "Post", ""], ["TUE", "", "Story"], ["WED", "Reel", ""], ["THU", "", "Draft"], ["FRI", "Post", ""],
            ].map(([day, first, second]) => (
              <div className="focus-calendar-day" key={day}>
                <span>{day}</span>
                {first && <i className={first === "Reel" ? "is-mint" : ""}>{first}</i>}
                {second && <i className="is-soft">{second}</i>}
              </div>
            ))}
          </div>
          <div className="focus-fragment-foot"><span>CONTENT CALENDAR</span><span>5 IDEAS IN MOTION</span></div>
        </article>

        <article className="focus-fragment focus-fragment-draft">
          <div className="focus-fragment-heading"><span>POST DRAFT <i className="focus-draft-dot" /></span><b>02</b></div>
          <span className="focus-draft-label">A NOTE TO YOUR COMMUNITY</span>
          <h3>Make space<br />for the good.</h3>
          <p>Some ideas need room to breathe. Here’s to making a little more of it.</p>
          <div className="focus-draft-footer"><span>CAPTION · 3 CHANNELS</span><span><Check size={12} /> READY TO REVIEW</span></div>
        </article>

        <article className="focus-fragment focus-fragment-feedback">
          <div className="focus-fragment-heading"><span><MessageCircle size={13} /> TEAM NOTE</span><b>03</b></div>
          <div className="focus-feedback-row"><span className="focus-feedback-avatar">MK</span><span><b>Mika K.</b><small>Creative partner</small></span></div>
          <p>“The opening feels right. Let’s keep this one simple.”</p>
          <div className="focus-feedback-status"><Check size={11} /> ADDED TO THE DRAFT</div>
        </article>

        <article className="focus-fragment focus-fragment-channels">
          <div><span className="focus-channel-label">CHANNEL PLAN</span><span className="focus-channel-state"><i /> ORGANIZED</span></div>
          <div className="focus-channel-logos">
            {SOCIAL_CHANNELS.map(({ name, icon }) => <span key={name} title={name}><BrandLogo icon={icon} /></span>)}
            <small>ONE IDEA · YOUR CHANNELS</small>
          </div>
        </article>
      </div>
      <div className="focus-scene-caption"><span>SCATTERED THOUGHTS, ONE CLEAR NEXT STEP.</span><span>BUILT TO FLOW TOGETHER <i>↗</i></span></div>
    </div>
  );
}

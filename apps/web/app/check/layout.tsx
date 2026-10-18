"use client";

import { useStore } from "@/lib/store";
import { Header } from "@/components/Header";
import { Icon } from "@/components/Icon";
import { Stepper } from "@/components/Stepper";
import s from "@/components/intake.module.css";

export default function IntakeLayout({ children }: LayoutProps<"/check">) {
  const { answersCleared } = useStore();
  return (
    <>
      <Header variant="intake" />
      <div className={`container ${s.body}`}>
        <Stepper />
        <main className={s.main}>
          {answersCleared && <p role="status" className={s.help}>Your household facts changed, so we cleared the follow-up answers. We’ll ask those questions again.</p>}
          {children}
        </main>
        <p className={s.privacy}>
          <Icon name="shield" size={16} style={{ color: "var(--blue)" }} />
          Your answers stay on this page. Nothing is saved.
        </p>
      </div>
    </>
  );
}

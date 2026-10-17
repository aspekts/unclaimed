import { Header } from "@/components/Header";
import { Icon } from "@/components/Icon";
import { Stepper } from "@/components/Stepper";
import s from "@/components/intake.module.css";

export default function IntakeLayout({ children }: LayoutProps<"/check">) {
  return (
    <>
      <Header variant="intake" />
      <div className={`container ${s.body}`}>
        <Stepper />
        <main className={s.main}>{children}</main>
        <p className={s.privacy}>
          <Icon name="shield" size={16} style={{ color: "var(--blue)" }} />
          Your answers stay on this page. Nothing is saved.
        </p>
      </div>
    </>
  );
}

import { Header } from "@/components/Header";
import { Capybara } from "@/components/Capybara";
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
          <Capybara pose="hush" size={40} />
          Your answers stay on this page. Nothing is saved.
        </p>
      </div>
    </>
  );
}

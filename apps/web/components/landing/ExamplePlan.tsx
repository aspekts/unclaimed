import { EstimateNotice } from "@/components/EstimateNotice";
import { SampleTag } from "@/components/Header";
import { ENTITLEMENTS } from "@/lib/copy";
import { formatRange } from "@/lib/facts";
import { JAMIE_EXAMPLE as J } from "@/lib/landing-example";
import s from "./landing.module.css";

const name = (id: string) => ENTITLEMENTS[id]?.name ?? id;
const leftOut = J.leftOutUnknown.map(name).join(" and ");

/** A real, recorded result in miniature: what the plan screen says, for a made-up household. */
export function ExamplePlan() {
  return (
    <section aria-labelledby="example-title" className={`card ${s.example}`}>
      <div className={s.exampleHead}>
        <SampleTag />
        <h2 id="example-title" className={s.exampleTitle}>
          Jamie&apos;s three, as an example
        </h2>
        <p className={s.exampleWho}>A made-up single parent in Glasgow, working about 20 hours a week.</p>
      </div>
      <EstimateNotice text={J.estimateNotice} iconSize={20} className={s.exampleNotice} />
      <ol className={s.rows}>
        {J.actions.map((a, i) => (
          <li key={a.id}>
            <span aria-hidden="true" className={s.rank}>
              {i + 1}
            </span>
            <span className={s.rowName}>
              <strong>{a.name}</strong>
              <span>{a.note}</span>
            </span>
            <span className={s.rowValue}>
              {formatRange(a.value)}
              <span>first year</span>
            </span>
          </li>
        ))}
      </ol>
      <p className={s.exampleFoot}>
        Picked from {J.feasiblePortfolioCount} combinations that could be claimed together. Left out: {leftOut}, because
        we couldn&apos;t verify what they&apos;re worth.
      </p>
    </section>
  );
}

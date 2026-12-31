import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import type { Stock } from "./api";

const HEIGHT = 200;
const TOP = 12;
const BOTTOM = 28; // room for the dates
const LEFT = 60; // room for the prices

export default function StockChart({ stock }: { stock: Stock }) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(600);
  const [active, setActive] = useState<number | null>(null);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  const { points } = stock;
  const last = points.length - 1;
  const ticks = niceTicks(points.map((p) => p.price));
  const low = ticks[0];
  const high = ticks[ticks.length - 1];
  const right = width - 10;
  const x = (i: number) => LEFT + (i / last) * (right - LEFT);
  const y = (price: number) =>
    TOP + ((high - price) / (high - low)) * (HEIGHT - TOP - BOTTOM);
  const line = points.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p.price)}`).join("");

  function point(event: PointerEvent) {
    const left = event.clientX - box.current!.getBoundingClientRect().left;
    const i = Math.round(((left - LEFT) / (right - LEFT)) * last);
    setActive(Math.min(last, Math.max(0, i)));
  }

  function keys(event: KeyboardEvent) {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    event.preventDefault();
    setActive((i) => Math.min(last, Math.max(0, (i ?? last) + step)));
  }

  const money = (value: number) =>
    value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const up = stock.change >= 0;
  const change = `${up ? "▲ +" : "▼ −"}${money(Math.abs(stock.change))} (${up ? "+" : "−"}${Math.abs(stock.percent).toFixed(1)}%)`;
  const shown = active === null ? null : points[active];

  return (
    <figure className="stock">
      <figcaption>
        <span>
          {stock.name} ({stock.symbol})
        </span>
        <strong>
          {money(stock.price)} <small>{stock.currency}</small>
        </strong>
        <span>
          {change} <span className="note">since {stock.since}</span>
        </span>
      </figcaption>

      <div
        ref={box}
        className="plot"
        tabIndex={0}
        role="img"
        aria-label={`Line chart of ${stock.name} over ${stock.period}. Use the arrow keys to read each price.`}
        onPointerMove={point}
        onPointerDown={point}
        onPointerLeave={() => setActive(null)}
        onFocus={() => setActive((i) => i ?? last)}
        onBlur={() => setActive(null)}
        onKeyDown={keys}
      >
        <svg width={width} height={HEIGHT} aria-hidden="true">
          {ticks.map((tick) => (
            <g key={tick}>
              <line className="grid" x1={LEFT} x2={right} y1={y(tick)} y2={y(tick)} />
              <text x={LEFT - 8} y={y(tick)} dy="0.32em" textAnchor="end">
                {tick.toLocaleString("en-US")}
              </text>
            </g>
          ))}
          <text x={LEFT} y={HEIGHT - 6}>
            {points[0].label}
          </text>
          <text x={right} y={HEIGHT - 6} textAnchor="end">
            {points[last].label}
          </text>
          {active !== null && (
            <line className="crosshair" x1={x(active)} x2={x(active)} y1={TOP} y2={HEIGHT - BOTTOM} />
          )}
          <path className="line" d={line} />
          <circle className="dot" cx={x(active ?? last)} cy={y(points[active ?? last].price)} r={5} />
        </svg>
        {shown && active !== null && (
          <div
            className="tooltip"
            role="status"
            style={
              x(active) > width / 2
                ? { right: width - x(active) + 10 }
                : { left: x(active) + 10 }
            }
          >
            <strong>{money(shown.price)}</strong> {shown.label}
          </div>
        )}
      </div>

      <details>
        <summary>All prices</summary>
        <div className="prices">
          <table>
            <tbody>
              {[...points].reverse().map((p, i) => (
                <tr key={i}>
                  <th scope="row">{p.label}</th>
                  <td>{money(p.price)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      <p className="note">Yahoo Finance, updated {stock.updated}. Prices may be delayed.</p>
    </figure>
  );
}

// Round numbers that cover all the prices, e.g. 134, 136, 138, 140, 142
function niceTicks(prices: number[]): number[] {
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const rough = (max - min || Math.abs(max) * 0.02 || 1) / 4;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((n) => n * power).find((s) => s >= rough)!;
  const first = Math.floor(min / step);
  const count = Math.max(1, Math.ceil(max / step) - first);
  const digits = Math.max(0, -Math.floor(Math.log10(step)));
  return Array.from({ length: count + 1 }, (_, i) => +((first + i) * step).toFixed(digits));
}

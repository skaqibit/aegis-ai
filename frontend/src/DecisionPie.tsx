import { Cell, Pie, PieChart } from 'recharts'
import type { Decision } from './contracts'

export default function DecisionPie({ series, active, setActive }: {
  series: { name: Decision, value: number }[]
  active?: number
  setActive: (index?: number) => void
}) {
  return <PieChart width={164} height={164}>
    <Pie data={series} dataKey="value" innerRadius={61} outerRadius={80} paddingAngle={2} stroke="none"
      startAngle={90} endAngle={-270} isAnimationActive={false}
      onMouseEnter={(_, i) => setActive(i)} onMouseLeave={() => setActive(undefined)}>
      {series.map(({name}, i) => <Cell key={name} fill={'var(--' + name + ')'} opacity={active === undefined || i === active ? 1 : .3}/>)}
    </Pie>
  </PieChart>
}

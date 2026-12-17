import { Cell, Pie, PieChart } from 'recharts'
import type { Decision } from './contracts'

export default function DecisionPie({ series, active, setActive }: {
  series: { name: Decision, value: number }[]
  active?: number
  setActive: (index?: number) => void
}) {
  return <PieChart width={264} height={142}>
    <Pie data={series} dataKey="value" cx={127} cy={127} innerRadius={94} outerRadius={126} cornerRadius={3} paddingAngle={2} stroke="none"
      startAngle={180} endAngle={0} isAnimationActive={false}
      onMouseEnter={(_, i) => setActive(i)} onMouseLeave={() => setActive(undefined)}>
      {series.map(({name}, i) => <Cell key={name} fill={'var(--' + name + ')'} opacity={active === undefined || i === active ? 1 : .3}/>)}
    </Pie>
  </PieChart>
}

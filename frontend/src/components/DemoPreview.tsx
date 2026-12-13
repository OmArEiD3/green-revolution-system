import React, { useState } from 'react';
import {
  ArrowUpLeft, Building2, CalendarDays, Check, CircleDollarSign, Clock3,
  FileBarChart2, House, MapPinned, ReceiptText, Settings, ShieldCheck, Truck, Users,
} from 'lucide-react';

type DemoSection =
  | 'dashboard' | 'members' | 'delivery' | 'map' | 'commercial'
  | 'streets' | 'collections' | 'receipts' | 'financials' | 'reports' | 'settings';

const sections: { id: DemoSection; label: string; icon: React.ElementType }[] = [
  { id: 'dashboard', label: 'الرئيسية', icon: House },
  { id: 'members', label: 'الأعضاء', icon: Users },
  { id: 'delivery', label: 'خط السير', icon: Truck },
  { id: 'map', label: 'الخريطة', icon: MapPinned },
  { id: 'commercial', label: 'التجاري', icon: Building2 },
  { id: 'streets', label: 'الشوارع', icon: MapPinned },
  { id: 'collections', label: 'التحصيل', icon: CircleDollarSign },
  { id: 'receipts', label: 'الإيصالات', icon: ReceiptText },
  { id: 'financials', label: 'الماليات', icon: ShieldCheck },
  { id: 'reports', label: 'التقارير', icon: FileBarChart2 },
  { id: 'settings', label: 'الإعدادات', icon: Settings },
];

const sampleRows = [
  { name: 'عضو تجريبي ١', street: 'شارع تجريبي ١', amount: '٣٥٠٫٠٠', status: 'مسدد' },
  { name: 'عضو تجريبي ٢', street: 'شارع تجريبي ٢', amount: '٢٥٠٫٠٠', status: 'متبقي' },
  { name: 'عضو تجريبي ٣', street: 'شارع تجريبي ٣', amount: '٤٠٠٫٠٠', status: 'مسدد' },
];

const kpis = [
  { title: 'الأعضاء', value: '١٢٤', note: 'بيانات تجريبية', icon: Users, tone: 'emerald' },
  { title: 'الجهات التجارية', value: '١٨', note: 'بيانات تجريبية', icon: Building2, tone: 'blue' },
  { title: 'إجمالي المحصل', value: '٢٨٬٤٥٠', note: 'جنيه تجريبي', icon: CircleDollarSign, tone: 'teal' },
  { title: 'المتبقي للتحصيل', value: '٦٬٢٠٠', note: 'جنيه تجريبي', icon: Clock3, tone: 'amber' },
];

const sectionHeadings: Record<DemoSection, { title: string; description: string }> = {
  dashboard: { title: 'لوحة المتابعة', description: 'نظرة سريعة على مؤشرات النظام وحركة التحصيل.' },
  members: { title: 'دليل الأعضاء', description: 'عرض توضيحي لقائمة الأعضاء وبياناتها الأساسية.' },
  delivery: { title: 'خط السير والتسليم', description: 'متابعة مسار تجريبي لتسليم الإيصالات.' },
  map: { title: 'الخريطة الحية', description: 'تصور توضيحي للمواقع؛ لا يعرض أي إحداثيات حقيقية.' },
  commercial: { title: 'الجهات التجارية', description: 'إدارة تجريبية للاشتراكات التجارية.' },
  streets: { title: 'الشوارع', description: 'ملخص تجريبي لتوزيع الأعضاء على الشوارع.' },
  collections: { title: 'متابعة التحصيل', description: 'استعراض مبالغ افتراضية وحالات السداد.' },
  receipts: { title: 'مركز الإيصالات', description: 'حالات افتراضية للاستلام والتسليم.' },
  financials: { title: 'المركز المالي', description: 'ملخص توضيحي لحركة الصندوق والمصروفات.' },
  reports: { title: 'التقارير', description: 'نماذج العرض والتصدير المتاحة في النظام.' },
  settings: { title: 'إعدادات النظام', description: 'معاينة شكل إعدادات النظام.' },
};

function Panel({ children, className = '' }: { children: React.ReactNode; className?: string }) {
  return <section className={`rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 ${className}`}>{children}</section>;
}

function DataTable({ rows = sampleRows }: { rows?: typeof sampleRows }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[540px] text-right text-sm">
        <thead>
          <tr className="border-b border-slate-100 text-xs text-slate-500">
            <th className="px-3 py-3 font-bold">الاسم</th>
            <th className="px-3 py-3 font-bold">النطاق</th>
            <th className="px-3 py-3 font-bold">المبلغ التجريبي</th>
            <th className="px-3 py-3 font-bold">الحالة</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.name} className="border-b border-slate-50 last:border-0">
              <td className="px-3 py-4 font-bold text-slate-800">{row.name}</td>
              <td className="px-3 py-4 text-slate-500">{row.street}</td>
              <td className="px-3 py-4 font-bold text-slate-800">{row.amount} ج.م</td>
              <td className="px-3 py-4">
                <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${row.status === 'مسدد' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}`}>
                  {row.status}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export const DemoPreview: React.FC = () => {
  const [active, setActive] = useState<DemoSection>('dashboard');
  const heading = sectionHeadings[active];

  return (
    <div dir="rtl" className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-30 border-b border-emerald-800 bg-emerald-950 text-white shadow-lg">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-emerald-400 text-2xl shadow-lg">🌱</div>
            <div className="min-w-0">
              <div className="truncate font-black">الثورة الخضراء</div>
              <div className="hidden text-[11px] text-emerald-200 sm:block">معاينة داخلية للواجهات</div>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2 rounded-xl border border-amber-300/30 bg-amber-300/10 px-3 py-2 text-xs font-bold text-amber-100">
            <span className="h-2 w-2 rounded-full bg-amber-300" />
            بيانات افتراضية
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-5 px-4 py-5 pb-12 sm:px-6 sm:py-8">
        <div role="note" className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-amber-950">
          <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <p className="text-xs font-semibold leading-6 sm:text-sm">
            وضع معاينة آمن: كل الأسماء والأرقام هنا افتراضية، ولا يتصل هذا العرض بقاعدة بيانات العميل أو يرسل أي طلبات إلى الخادم.
          </p>
        </div>

        <nav aria-label="أقسام المعاينة" className="flex gap-2 overflow-x-auto rounded-2xl border border-slate-200 bg-white p-2 shadow-sm">
          {sections.map((section) => {
            const Icon = section.icon;
            const selected = active === section.id;
            return (
              <button
                key={section.id}
                type="button"
                aria-current={selected ? 'page' : undefined}
                onClick={() => setActive(section.id)}
                className={`flex shrink-0 items-center gap-2 rounded-xl px-3.5 py-2.5 text-xs font-bold transition-colors ${selected ? 'bg-emerald-800 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'}`}
              >
                <Icon className="h-4 w-4" />
                {section.label}
              </button>
            );
          })}
        </nav>

        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <p className="mb-1 text-xs font-bold text-emerald-700">منظومة الإدارة الميدانية <span className="mx-1 text-slate-300">/</span> معاينة</p>
            <h1 className="text-2xl font-black tracking-tight text-slate-950 sm:text-3xl">{heading.title}</h1>
            <p className="mt-1 text-sm text-slate-500">{heading.description}</p>
          </div>
          <div className="inline-flex w-fit items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 shadow-sm">
            <CalendarDays className="h-4 w-4 text-emerald-700" />
            سبتمبر ٢٠٢٦
          </div>
        </div>

        {active === 'dashboard' && (
          <>
            <section className="relative overflow-hidden rounded-3xl bg-gradient-to-l from-emerald-950 via-slate-900 to-slate-900 p-5 text-white shadow-xl sm:p-7">
              <div className="relative z-10 flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
                <div className="max-w-2xl">
                  <span className="inline-flex items-center gap-2 rounded-full border border-emerald-300/20 bg-white/5 px-3 py-1 text-xs font-bold text-emerald-200">
                    <span className="h-2 w-2 rounded-full bg-emerald-400" />
                    لوحة متابعة تجريبية
                  </span>
                  <h2 className="mt-3 text-xl font-black sm:text-2xl">كل مؤشراتك في مكان واحد</h2>
                  <p className="mt-2 max-w-xl text-sm leading-6 text-slate-300">استعرض الأعضاء والتحصيل والإيصالات والماليات من لوحة موحدة.</p>
                </div>
                <div className="w-full max-w-sm rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="mb-2 flex items-center justify-between text-xs font-bold text-slate-200">
                    <span>إنجاز التحصيل التجريبي</span><span className="text-emerald-300">٧٨٪</span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full bg-white/10">
                    <div className="h-full w-[78%] rounded-full bg-gradient-to-l from-emerald-300 to-teal-400" />
                  </div>
                  <div className="mt-2 text-[11px] text-slate-400">قيمة توضيحية فقط</div>
                </div>
              </div>
            </section>

            <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
              {kpis.map((item) => {
                const Icon = item.icon;
                const tone = item.tone === 'amber' ? 'bg-amber-50 text-amber-700' : item.tone === 'blue' ? 'bg-blue-50 text-blue-700' : 'bg-emerald-50 text-emerald-700';
                return (
                  <Panel key={item.title} className="card-hover-effect p-4 sm:p-5">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="text-xs font-bold text-slate-500">{item.title}</div>
                        <div className="mt-2 text-2xl font-black tracking-tight text-slate-950 sm:text-3xl">{item.value}</div>
                        <div className="mt-1 text-[11px] font-semibold text-slate-400">{item.note}</div>
                      </div>
                      <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${tone}`}><Icon className="h-5 w-5" /></div>
                    </div>
                  </Panel>
                );
              })}
            </div>

            <div className="grid gap-5 xl:grid-cols-2">
              <Panel>
                <div className="mb-4 flex items-center justify-between gap-2">
                  <h2 className="font-black">آخر سجلات التحصيل التجريبية</h2>
                  <button type="button" onClick={() => setActive('collections')} className="inline-flex items-center gap-1 text-xs font-bold text-emerald-700 hover:text-emerald-900">عرض التحصيل <ArrowUpLeft className="h-4 w-4" /></button>
                </div>
                <DataTable rows={sampleRows.slice(0, 2)} />
              </Panel>
              <Panel>
                <h2 className="mb-4 font-black">ملخص الإيصالات</h2>
                <div className="grid grid-cols-3 gap-2 text-center">
                  {[
                    ['تم التسليم', '٧٦', 'emerald'],
                    ['جاهز للتسليم', '١٢', 'blue'],
                    ['قيد الاستلام', '٨', 'amber'],
                  ].map(([label, value, tone]) => (
                    <div key={label} className={`rounded-xl border p-3 ${tone === 'emerald' ? 'border-emerald-100 bg-emerald-50' : tone === 'blue' ? 'border-blue-100 bg-blue-50' : 'border-amber-100 bg-amber-50'}`}>
                      <div className="text-[11px] font-bold text-slate-600">{label}</div>
                      <div className="mt-1 text-2xl font-black text-slate-900">{value}</div>
                    </div>
                  ))}
                </div>
                <div className="mt-4 flex items-center gap-2 text-xs font-semibold text-slate-500"><Check className="h-4 w-4 text-emerald-600" /> مؤشرات تجريبية للعرض فقط</div>
              </Panel>
            </div>
          </>
        )}

        {(active === 'members' || active === 'commercial' || active === 'collections') && (
          <Panel>
            <div className="mb-4 flex items-center justify-between gap-3">
              <div className="font-black">{active === 'collections' ? 'سجل التحصيل التجريبي' : active === 'commercial' ? 'دليل الجهات التجريبية' : 'قائمة الأعضاء التجريبية'}</div>
              <span className="rounded-lg bg-slate-100 px-2.5 py-1.5 text-[11px] font-bold text-slate-500">قراءة فقط</span>
            </div>
            <DataTable />
          </Panel>
        )}

        {active === 'delivery' && (
          <div className="grid gap-3 sm:grid-cols-3">
            {sampleRows.map((row, index) => (
              <Panel key={row.name} className="flex items-center gap-4">
                <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700 font-black">{index + 1}</div>
                <div><div className="font-black">{row.name}</div><div className="mt-1 text-xs text-slate-500">{row.street} · محطة تجريبية</div></div>
              </Panel>
            ))}
          </div>
        )}

        {active === 'map' && (
          <Panel>
            <div className="grid min-h-72 place-items-center rounded-xl border border-dashed border-emerald-200 bg-[radial-gradient(circle_at_center,_rgba(16,185,129,0.12),_transparent_60%)]">
              <div className="text-center">
                <MapPinned className="mx-auto h-10 w-10 text-emerald-700" />
                <div className="mt-3 font-black">خريطة توضيحية</div>
                <div className="mt-1 text-xs text-slate-500">لا توجد إحداثيات أو مواقع حقيقية في وضع المعاينة</div>
              </div>
            </div>
          </Panel>
        )}

        {active === 'streets' && (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-5">
            {Array.from({ length: 8 }, (_, i) => (
              <Panel key={i} className="p-4">
                <div className="text-xs font-bold text-slate-500">شارع تجريبي {i + 1}</div>
                <div className="mt-2 text-2xl font-black text-slate-900">{12 + i * 3}</div>
                <div className="mt-1 text-[11px] text-slate-400">عضو افتراضي</div>
              </Panel>
            ))}
          </div>
        )}

        {(active === 'receipts' || active === 'financials' || active === 'reports' || active === 'settings') && (
          <Panel>
            <div className="mb-4 flex items-center gap-2">
              {active === 'receipts' ? <ReceiptText className="h-5 w-5 text-emerald-700" /> : active === 'financials' ? <CircleDollarSign className="h-5 w-5 text-emerald-700" /> : active === 'reports' ? <FileBarChart2 className="h-5 w-5 text-emerald-700" /> : <Settings className="h-5 w-5 text-emerald-700" />}
              <h2 className="font-black">{heading.title} · بيانات افتراضية</h2>
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              {[
                ['حالة توضيحية', 'مكتمل'],
                ['آخر تحديث', 'للعرض فقط'],
                ['مصدر البيانات', 'افتراضي'],
              ].map(([label, value]) => (
                <div key={label} className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                  <div className="text-xs font-semibold text-slate-500">{label}</div>
                  <div className="mt-1 font-black text-slate-800">{value}</div>
                </div>
              ))}
            </div>
            <button disabled type="button" className="mt-5 rounded-xl bg-slate-100 px-4 py-2.5 text-xs font-bold text-slate-400">الإجراءات معطلة في المعاينة</button>
          </Panel>
        )}

        <footer className="pb-4 text-center text-[11px] font-semibold text-slate-400">
          هذه الشاشة للعرض البصري فقط · لا تمثل سجلات العميل
        </footer>
      </main>
    </div>
  );
};

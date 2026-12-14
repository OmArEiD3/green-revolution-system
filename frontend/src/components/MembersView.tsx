import React, { useState, useEffect } from 'react';
import { Users, Search, Phone, MapPin, Plus, Shield, ChevronLeft, X, Building2, ArrowLeftRight, Map } from 'lucide-react';
import { Member } from '../types';
import { membersApi } from '../api/client';
import { LocationPickerModal } from './LocationPickerModal';

interface MembersViewProps {
  onOpenAddMember: () => void;
  onSelectMember: (memberId: number) => void;
  selectedStreet?: number | null;
  memberType?: 'RESIDENTIAL' | 'COMMERCIAL';
}

export const MembersView: React.FC<MembersViewProps> = ({
  onOpenAddMember,
  onSelectMember,
  selectedStreet,
  memberType = 'RESIDENTIAL',
}) => {
  const [members, setMembers] = useState<Member[]>([]);
  const [search, setSearch] = useState('');
  const [streetFilter, setStreetFilter] = useState<number | string>(selectedStreet || '');
  const [loading, setLoading] = useState(true);
  const [movingId, setMovingId] = useState<number | null>(null);
  const [pickingMember, setPickingMember] = useState<Member | null>(null);

  const isCommercial = memberType === 'COMMERCIAL';

  const fetchMembers = () => {
    setLoading(true);
    membersApi
      .list({
        street: streetFilter || undefined,
        search: search || undefined,
        member_type: memberType,
      } as any)
      .then(setMembers)
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (selectedStreet) setStreetFilter(selectedStreet);
  }, [selectedStreet]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchMembers();
    }, 150);
    return () => clearTimeout(timer);
  }, [search, streetFilter, memberType]);

  const handleMoveCategory = async (e: React.MouseEvent, member: Member) => {
    e.stopPropagation();
    const newType = isCommercial ? 'RESIDENTIAL' : 'COMMERCIAL';
    const confirmMsg = isCommercial
      ? `نقل "${member.full_name}" إلى قائمة الأعضاء الأساسيين؟`
      : `نقل "${member.full_name}" إلى القائمة التجارية؟`;
    if (!window.confirm(confirmMsg)) return;
    setMovingId(member.id);
    try {
      await membersApi.update(member.id, { member_type: newType } as any);
      fetchMembers();
    } catch (err) {
      console.error(err);
    } finally {
      setMovingId(null);
    }
  };

  return (
    <div className="space-y-4 animate-slide-up">
      {/* Header & Controls */}
      <div className="surface-3d p-4 sm:p-5 rounded-3xl flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h1 className="text-xl font-black text-slate-900 flex items-center gap-2.5">
              <div className={`w-10 h-10 rounded-2xl flex items-center justify-center ${isCommercial ? 'icon-3d-indigo' : 'icon-3d-emerald'}`}>
                {isCommercial ? (
                  <Building2 className="w-5 h-5" />
                ) : (
                  <Users className="w-5 h-5" />
                )}
              </div>
              <span>{isCommercial ? 'دليل الجهات التجارية' : 'دليل وسجل الأعضاء'}</span>
            </h1>
            <span className="px-3 py-0.5 rounded-full bg-emerald-100/80 text-emerald-900 text-xs font-black border border-emerald-200 tabular-nums">
              {members.length} {isCommercial ? 'جهة تجارية' : 'عضو مسجل'}
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            {isCommercial
              ? 'المطوّرين، المكاتب، والشركات المسجلة بمنطقة الثورة الخضراء (منفصلين عن الأعضاء الأساسيين)'
              : 'البحث الفوري بالاسم أو رقم الموبايل أو الرقم القومي لجميع شوارع الثورة الخضراء'}
          </p>
        </div>

        <button
          onClick={onOpenAddMember}
          className="flex items-center justify-center gap-2 px-5 py-3 rounded-2xl btn-3d-primary text-white font-black text-xs sm:text-sm cursor-pointer"
        >
          <Plus className="w-4 h-4 stroke-[3]" />
          <span>{isCommercial ? '+ إضافة جهة تجارية' : '+ إضافة عضو جديد'}</span>
        </button>
      </div>

      {/* Quick Search & Street Filter Bar */}
      <div className="space-y-3">
        {/* Search Bar */}
        <div className="relative">
          <Search className="w-5 h-5 text-emerald-700 absolute right-4 top-3.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="ابحث بالاسم بالكامل، رقم الهاتف، أو الرقم القومي..."
            className="w-full pr-12 pl-10 py-3.5 bg-white rounded-2xl border border-slate-300 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-500/15 outline-none text-sm font-semibold text-slate-900 shadow-sm transition-all"
          />
          {search && (
            <button
              onClick={() => setSearch('')}
              className="absolute left-3.5 top-3.5 p-1 rounded-lg bg-slate-100 text-slate-400 hover:text-slate-700 hover:bg-slate-200 transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* Street Quick Filter Pills (Scrollable on Mobile) */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1.5 scrollbar-none snap-x">
          <button
            onClick={() => setStreetFilter('')}
            className={`snap-start px-3.5 py-2 rounded-xl text-xs font-bold whitespace-nowrap transition-all active:scale-95 cursor-pointer ${
              streetFilter === ''
                ? 'bg-emerald-800 text-white shadow-sm'
                : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
            }`}
          >
            جميع الشوارع (1 - 20)
          </button>
          {Array.from({ length: 20 }, (_, i) => i + 1).map((s) => (
            <button
              key={s}
              onClick={() => setStreetFilter(s)}
              className={`snap-start px-3.5 py-2 rounded-xl text-xs font-bold whitespace-nowrap transition-all active:scale-95 cursor-pointer ${
                streetFilter === s
                  ? 'bg-emerald-700 text-white shadow-sm'
                  : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
              }`}
            >
              شارع {s}
            </button>
          ))}
        </div>
      </div>

      {/* Members Cards Grid */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-44 rounded-3xl skeleton-shimmer" />
          ))}
        </div>
      ) : members.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-3xl border border-dashed border-slate-300 p-8">
          <div className="w-14 h-14 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto mb-3">
            <Users className="w-7 h-7" />
          </div>
          <h3 className="font-bold text-slate-800 text-base">لم يتم العثور على أي أعضاء</h3>
          <p className="text-xs text-slate-400 mt-1">تأكد من كتابة الاسم أو رقم الموبايل بشكل دقيق</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4">
          {members.map((m) => (
            <div
              key={m.id}
              onClick={() => onSelectMember(m.id)}
              className="surface-3d surface-3d-hover p-4 sm:p-5 rounded-3xl cursor-pointer group flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2 mb-3">
                  <div className="flex-1 min-w-0">
                    <h3 className="font-black text-slate-900 text-base group-hover:text-emerald-800 transition-colors line-clamp-1">
                      {m.full_name}
                    </h3>
                    <div className="flex items-center gap-2 text-xs text-slate-500 mt-1 flex-wrap">
                      <span className="font-bold text-slate-700 bg-slate-100/80 px-2.5 py-0.5 rounded-lg border border-slate-200 text-xs">
                        شارع {m.street_number}
                      </span>
                      {isCommercial && (
                        <span className="font-bold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded-lg border border-indigo-200 text-[10px]">
                          تجاري
                        </span>
                      )}
                      {m.national_id && <span className="font-mono text-[11px] text-slate-400">• {m.national_id}</span>}
                    </div>
                  </div>

                  <div className={`w-10 h-10 rounded-2xl font-black text-xs flex items-center justify-center shrink-0 ${isCommercial ? 'icon-3d-indigo' : 'icon-3d-emerald'}`}>
                    {m.street_number}
                  </div>
                </div>

                {/* Direct Mobile Quick Actions */}
                <div className="pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2 flex-wrap">
                  {m.mobile_number ? (
                    <a
                      href={`tel:${m.mobile_number}`}
                      onClick={(e) => e.stopPropagation()}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-50 hover:bg-emerald-50 text-slate-800 hover:text-emerald-800 border border-slate-200 hover:border-emerald-300 text-xs font-black transition-colors"
                    >
                      <Phone className="w-3.5 h-3.5 text-emerald-600" />
                      <span className="font-mono">{m.mobile_number}</span>
                    </a>
                  ) : (
                    <span className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-50 text-slate-400 border border-slate-200 text-xs font-bold">
                      لا يوجد رقم موبايل
                    </span>
                  )}

                  <div className="flex items-center gap-1.5">
                    {m.latitude != null && m.longitude != null ? (
                      <div className="flex items-center gap-1">
                        <a
                          href={`https://www.google.com/maps?q=${m.latitude},${m.longitude}`}
                          target="_blank"
                          rel="noreferrer"
                          onClick={(e) => e.stopPropagation()}
                          className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-300 text-[11px] font-black transition-colors"
                          title="الموقع محدد على الخريطة (انقر للفتح في خرائط جوجل GPS)"
                        >
                          <MapPin className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                          <span>GPS</span>
                        </a>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setPickingMember(m);
                          }}
                          className="p-1.5 rounded-xl bg-slate-50 hover:bg-slate-100 text-slate-600 border border-slate-200 text-[11px] transition-colors"
                          title="تعديل الموقع على الخريطة"
                        >
                          <Map className="w-3.5 h-3.5 text-slate-600" />
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setPickingMember(m);
                        }}
                        className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 text-[11px] font-bold transition-colors"
                        title="تحديد الموقع الجغرافي للعقار الآن"
                      >
                        <MapPin className="w-3.5 h-3.5 text-amber-600 shrink-0" />
                        <span>تحديد الموقع</span>
                      </button>
                    )}

                    {m.has_guard && (
                      <span className="text-[11px] text-slate-600 font-semibold flex items-center gap-1 bg-slate-50 px-2.5 py-1 rounded-xl border border-slate-200">
                        <Shield className="w-3 h-3 text-emerald-600" />
                        {m.guard_name ? m.guard_name : 'غفير'}
                      </span>
                    )}

                    <button
                      onClick={(e) => handleMoveCategory(e, m)}
                      disabled={movingId === m.id}
                      title={isCommercial ? 'نقل إلى الأعضاء الأساسيين' : 'نقل إلى التجاري'}
                      className="flex items-center gap-1 p-2 rounded-xl bg-slate-50 hover:bg-amber-50 text-slate-500 hover:text-amber-700 border border-slate-200 hover:border-amber-300 text-[11px] font-black transition-colors disabled:opacity-50"
                    >
                      <ArrowLeftRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>

              {/* Action Trigger Link */}
              <div className="mt-3.5 pt-2.5 border-t border-slate-100 flex items-center justify-between text-xs font-bold text-emerald-700 group-hover:text-emerald-900">
                <span>فتح ملف العضو ومستحقات الشهر</span>
                <ChevronLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Interactive Location Picker Modal */}
      {pickingMember && (
        <LocationPickerModal
          isOpen={Boolean(pickingMember)}
          latitude={pickingMember.latitude != null ? Number(pickingMember.latitude) : null}
          longitude={pickingMember.longitude != null ? Number(pickingMember.longitude) : null}
          memberName={pickingMember.full_name}
          streetNumber={pickingMember.street_number}
          memberType={pickingMember.member_type}
          onSave={async (lat, lng) => {
            try {
              await membersApi.update(pickingMember.id, {
                latitude: lat,
                longitude: lng,
              });
              setPickingMember(null);
              fetchMembers();
            } catch (err) {
              console.error('Failed to update coordinates:', err);
              alert('فشل حفظ إحداثيات الموقع');
            }
          }}
          onClose={() => setPickingMember(null)}
        />
      )}
    </div>
  );
};

export function PagePlaceholder({ title, task }: { title: string; task: string }) {
  return (
    <div className="rounded-lg border border-dashed border-neutral-300 bg-white p-8">
      <h1 className="text-lg font-semibold text-neutral-900">{title}</h1>
      <p className="mt-1 text-sm text-neutral-500">Implemented in {task}.</p>
    </div>
  );
}

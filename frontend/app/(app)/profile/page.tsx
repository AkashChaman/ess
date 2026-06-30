"use client";

import { isAxiosError } from "axios";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState, type ChangeEvent, type FormEvent } from "react";

import { getMyProfile, updateMyProfile, uploadMyPhoto } from "@/lib/api/employees";
import type { EmployeeProfile, ProfileUpdateRequest } from "@/lib/types";

const MAX_PHOTO_BYTES = 2 * 1024 * 1024;

function ProfilePhoto({ profile }: { profile: EmployeeProfile }) {
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  async function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);

    if (!["image/jpeg", "image/png"].includes(file.type)) {
      setError("Only JPG and PNG images are accepted.");
      return;
    }
    if (file.size > MAX_PHOTO_BYTES) {
      setError("Image must be 2MB or smaller.");
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    setPreview(objectUrl);
    setIsUploading(true);
    try {
      await uploadMyPhoto(file);
      await queryClient.invalidateQueries({ queryKey: ["my-profile"] });
    } catch {
      setError("Upload failed. Please try again.");
    } finally {
      setIsUploading(false);
      URL.revokeObjectURL(objectUrl);
      setPreview(null);
    }
  }

  const photoSrc = preview ?? profile.photo_url;

  return (
    <div className="flex items-center gap-4">
      <div className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-full bg-neutral-100 text-lg font-medium text-neutral-500">
        {photoSrc ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={photoSrc} alt="Profile" className="h-full w-full object-cover" />
        ) : (
          profile.name.slice(0, 1).toUpperCase()
        )}
      </div>
      <div>
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={isUploading}
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm font-medium text-neutral-700 hover:bg-neutral-50 disabled:opacity-60"
        >
          {isUploading ? "Uploading…" : "Change photo"}
        </button>
        <p className="mt-1 text-xs text-neutral-500">JPG or PNG, up to 2MB.</p>
        {error && <p className="mt-1 text-xs text-status-rejected">{error}</p>}
        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png"
          className="hidden"
          onChange={handleFileChange}
        />
      </div>
    </div>
  );
}

function FieldRow({ label, value }: { label: string; value: string | null | undefined }) {
  return (
    <div>
      <dt className="text-xs font-medium uppercase tracking-wide text-neutral-500">{label}</dt>
      <dd className="mt-0.5 text-sm text-neutral-900">{value || "—"}</dd>
    </div>
  );
}

function PersonalDetailsForm({ profile }: { profile: EmployeeProfile }) {
  const queryClient = useQueryClient();
  const [isEditing, setIsEditing] = useState(false);
  const [form, setForm] = useState<ProfileUpdateRequest>({
    phone: profile.phone ?? "",
    address: profile.address ?? "",
    emergency_contact_name: profile.emergency_contact_name ?? "",
    emergency_contact_phone: profile.emergency_contact_phone ?? "",
  });
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setError(null);

    // Optimistic update: write the in-flight form values into the cache
    // immediately, then reconcile with the server response (or roll back
    // on failure) so the UI reflects the edit without waiting on the round trip.
    const previous = queryClient.getQueryData<EmployeeProfile>(["my-profile"]);
    if (previous) {
      queryClient.setQueryData<EmployeeProfile>(["my-profile"], { ...previous, ...form });
    }

    try {
      const updated = await updateMyProfile(form);
      queryClient.setQueryData(["my-profile"], updated);
      setIsEditing(false);
    } catch (err) {
      if (previous) queryClient.setQueryData(["my-profile"], previous);
      setError(isAxiosError(err) ? "Could not save changes. Please try again." : "Something went wrong.");
    } finally {
      setIsSaving(false);
    }
  }

  if (!isEditing) {
    return (
      <div>
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-neutral-900">Personal Details</h2>
          <button
            type="button"
            onClick={() => setIsEditing(true)}
            className="text-sm font-medium text-primary-600 hover:underline"
          >
            Edit
          </button>
        </div>
        <dl className="mt-3 grid grid-cols-2 gap-4">
          <FieldRow label="Phone" value={profile.phone} />
          <FieldRow label="Address" value={profile.address} />
          <FieldRow label="Emergency Contact Name" value={profile.emergency_contact_name} />
          <FieldRow label="Emergency Contact Phone" value={profile.emergency_contact_phone} />
        </dl>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2 className="text-sm font-semibold text-neutral-900">Personal Details</h2>
      <div className="mt-3 grid grid-cols-2 gap-4">
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-500">Phone</label>
          <input
            value={form.phone ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
            className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-500">Address</label>
          <input
            value={form.address ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, address: e.target.value }))}
            className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-500">Emergency Contact Name</label>
          <input
            value={form.emergency_contact_name ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, emergency_contact_name: e.target.value }))}
            className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-500">Emergency Contact Phone</label>
          <input
            value={form.emergency_contact_phone ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, emergency_contact_phone: e.target.value }))}
            className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
        </div>
      </div>

      {error && <p className="mt-2 text-sm text-status-rejected">{error}</p>}

      <div className="mt-4 flex gap-2">
        <button
          type="submit"
          disabled={isSaving}
          className="rounded-md bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
        >
          {isSaving ? "Saving…" : "Save"}
        </button>
        <button
          type="button"
          onClick={() => setIsEditing(false)}
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm font-medium text-neutral-700 hover:bg-neutral-50"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

export default function ProfilePage() {
  const { data: profile, isLoading } = useQuery({ queryKey: ["my-profile"], queryFn: getMyProfile });

  if (isLoading || !profile) {
    return <p className="text-sm text-neutral-500">Loading profile…</p>;
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <ProfilePhoto profile={profile} />
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="mb-3 text-sm font-semibold text-neutral-900">Employment Details</h2>
        <p className="mb-3 text-xs text-neutral-500">
          Managed by HR — contact HR Admin to request changes to these fields.
        </p>
        <dl className="grid grid-cols-2 gap-4">
          <FieldRow label="Employee Code" value={profile.employee_code} />
          <FieldRow label="Designation" value={profile.designation} />
          <FieldRow label="Department" value={profile.department?.name} />
          <FieldRow label="Manager" value={profile.manager?.name} />
          <FieldRow label="Joining Date" value={profile.joining_date} />
          <FieldRow label="Status" value={profile.status} />
        </dl>
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <PersonalDetailsForm profile={profile} />
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="mb-3 text-sm font-semibold text-neutral-900">Bank Details</h2>
        <dl className="grid grid-cols-2 gap-4">
          <FieldRow label="Account Number" value={profile.bank_account_no} />
          <FieldRow label="IFSC" value={profile.bank_ifsc} />
        </dl>
      </div>
    </div>
  );
}

-- CreateTable
CREATE TABLE "shift_config" (
    "id" TEXT NOT NULL DEFAULT 'default',
    "shift_start" TEXT NOT NULL DEFAULT '09:00',
    "late_threshold_minutes" INTEGER NOT NULL DEFAULT 15,
    "half_day_threshold_hours" INTEGER NOT NULL DEFAULT 4,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "shift_config_pkey" PRIMARY KEY ("id")
);

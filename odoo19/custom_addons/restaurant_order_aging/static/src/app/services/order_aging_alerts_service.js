/** @odoo-module **/

import { registry } from "@web/core/registry";
import { reactive } from "@odoo/owl";

/**
 * order_aging_alerts service
 * ---------------------------------------------------------------
 * Subscribes to the bus channel fired by
 * `restaurant.order.aging._fire_escalation_notification()`
 * (see models/restaurant_order_aging.py) and keeps a reactive list
 * of active alerts that the OrderAgingBanner and TicketWatchSystray
 * components render.
 *
 * Channel name (must match the Python side exactly):
 *   "restaurant_order_aging_branch_%s" % branch_id
 *
 * Payload shape sent by the backend:
 *   {
 *     ticket_id: int,
 *     name: str,            // ticket sequence, e.g. "ROA/00042"
 *     branch_id: int,
 *     level: "kitchen" | "waiter" | "manager",
 *     message: str,
 *     type: "warning" | "danger",
 *   }
 *
 * NOTE ON branch_id LOOKUP (verify this locally):
 * We assume the POS "pos" service exposes the loaded pos.config
 * record at `pos.config`, and that `restaurant_branch_pos` adds a
 * `branch_id` field to pos.config the same way it does to pos.order
 * (per the manifest note in __manifest__.py). If your pos.config
 * doesn't carry branch_id directly, adjust `_getBranchId()` below -
 * e.g. pull it from `pos.session.branch_id` or wherever
 * restaurant_branch_pos actually puts it.
 *
 * ONE ALERT PER TICKET:
 * A single ticket can escalate kitchen -> waiter -> manager over its
 * lifetime, each firing its own bus notification. We do NOT want three
 * separate stacked cards for the same ticket - we want ONE card that
 * upgrades in place (level/message/severity change, re-flagged as
 * unacknowledged, timestamp refreshed) each time it escalates further.
 * `_onNotification` below looks up any existing alert by `ticketId`
 * before deciding whether to push a new one or update in place.
 */

const MANAGER_REPEAT_MS = 15000; // re-beep every 15s while unacknowledged
let _nextAlertId = 1;

export const orderAgingAlertsService = {
    dependencies: ["bus_service", "pos"],

    start(env, { bus_service, pos }) {
        const state = reactive({
            alerts: /** @type {Array<object>} */ ([]),
        });

        let audioCtx = null;
        let managerRepeatTimer = null;

        function _getBranchId() {
            const cfg = pos && pos.config;
            if (!cfg) return null;
            const raw = cfg.branch_id;
            if (raw == null) return null;
            return typeof raw === "object" ? raw.id : raw;
        }

        function _ensureAudioContext() {
            if (!audioCtx) {
                const AudioContextCls = window.AudioContext || window.webkitAudioContext;
                if (!AudioContextCls) return null;
                audioCtx = new AudioContextCls();
            }
            if (audioCtx.state === "suspended") {
                audioCtx.resume().catch(() => {});
            }
            return audioCtx;
        }

        /**
         * Short synthesized beep - avoids bundling/shipping an audio
         * asset file just for this. Three distinct tone patterns, one
         * per severity tier, so kitchen/waiter/manager are actually
         * distinguishable by ear without looking at the screen:
         *   kitchen -> single soft tone
         *   waiter  -> two-tone, slightly more urgent
         *   manager -> three-tone, most urgent
         */
        function _playBeep(level) {
            const ctx = _ensureAudioContext();
            if (!ctx) return;

            const toneMap = {
                kitchen: [660],
                waiter: [660, 880],
                manager: [880, 1108, 880],
            };
            const tones = toneMap[level] || [660];
            let startTime = ctx.currentTime;
            for (const freq of tones) {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = "sine";
                osc.frequency.setValueAtTime(freq, startTime);
                gain.gain.setValueAtTime(0, startTime);
                gain.gain.linearRampToValueAtTime(0.25, startTime + 0.02);
                gain.gain.exponentialRampToValueAtTime(0.001, startTime + 0.28);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start(startTime);
                osc.stop(startTime + 0.3);
                startTime += 0.32;
            }
        }

        function _hasUnacknowledgedManagerAlert() {
            return state.alerts.some(
                (a) => a.level === "manager" && !a.acknowledged
            );
        }

        function _refreshManagerRepeatTimer() {
            const shouldRepeat = _hasUnacknowledgedManagerAlert();
            if (shouldRepeat && !managerRepeatTimer) {
                managerRepeatTimer = setInterval(() => {
                    if (_hasUnacknowledgedManagerAlert()) {
                        _playBeep("manager");
                    } else {
                        clearInterval(managerRepeatTimer);
                        managerRepeatTimer = null;
                    }
                }, MANAGER_REPEAT_MS);
            } else if (!shouldRepeat && managerRepeatTimer) {
                clearInterval(managerRepeatTimer);
                managerRepeatTimer = null;
            }
        }

        function _onNotification({ detail: notifications }) {
            for (const { payload, type } of notifications) {
                if (type !== "restaurant_order_aging_notification") {
                    continue;
                }

                const existing = state.alerts.find(
                    (a) => a.ticketId === payload.ticket_id
                );

                if (existing) {
                    // Same ticket escalated further (or the backend
                    // re-fired at the same level) - update in place
                    // instead of stacking a duplicate card.
                    existing.level = payload.level;
                    existing.message = payload.message;
                    existing.severity = payload.type;
                    existing.acknowledged = false;
                    existing.createdAt = Date.now();
                } else {
                    state.alerts.push({
                        id: _nextAlertId++,
                        ticketId: payload.ticket_id,
                        name: payload.name,
                        level: payload.level,
                        message: payload.message,
                        severity: payload.type, // "warning" | "danger"
                        acknowledged: false,
                        createdAt: Date.now(),
                    });
                }

                _playBeep(payload.level);
                _refreshManagerRepeatTimer();
            }
        }

        const branchId = _getBranchId();
        if (branchId) {
            bus_service.addChannel(`restaurant_order_aging_branch_${branchId}`);
        } else {
            console.warn(
                "[restaurant_order_aging] Could not resolve branch_id from " +
                "pos.config - kitchen/waiter/manager escalation banners " +
                "will not appear. Check _getBranchId() in " +
                "order_aging_alerts_service.js against your actual " +
                "pos.config field name."
            );
        }
        bus_service.addEventListener("notification", _onNotification);
        bus_service.start();

        return {
            state,
            acknowledge(alertId) {
                const alert = state.alerts.find((a) => a.id === alertId);
                if (alert) {
                    alert.acknowledged = true;
                    _refreshManagerRepeatTimer();
                }
            },
            dismiss(alertId) {
                const idx = state.alerts.findIndex((a) => a.id === alertId);
                if (idx !== -1) {
                    state.alerts.splice(idx, 1);
                    _refreshManagerRepeatTimer();
                }
            },
        };
    },
};

registry.category("services").add("order_aging_alerts", orderAgingAlertsService);
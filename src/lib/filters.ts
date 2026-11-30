import type { DashboardRow, PublicAccess } from './types'

// `unknown` stands for rows whose sharing could not be read (null)
export type PublicAccessOption = PublicAccess | 'unknown'

// The day filters hold what the user typed, so a field can be empty or hold
// a half-typed value. Each means "at least this many days ago": pruning is
// about old dashboards.
export interface DashboardFilters {
    name: string
    created: string
    lastUpdated: string
    // Only applied to rows that report views (the "not viewed" check)
    lastViewed: string
    neverViewedOnly: boolean
    // Empty: any access
    publicAccess: PublicAccessOption[]
}

export const EMPTY_FILTERS: DashboardFilters = {
    name: '',
    created: '',
    lastUpdated: '',
    lastViewed: '',
    neverViewedOnly: false,
    publicAccess: [],
}

const WHOLE_NUMBER = /^\d+$/

/** null for an empty field, NaN for anything but a whole number of days */
export const parseDays = (text: string): number | null => {
    const trimmed = text.trim()
    if (trimmed === '') {
        return null
    }
    return WHOLE_NUMBER.test(trimmed) ? Number(trimmed) : Number.NaN
}

export const daysAreValid = (text: string) => !Number.isNaN(parseDays(text))

// A row with no value matches no set filter. An invalid value matches
// nothing, so a typo never widens what is shown (and can be deleted).
const atLeast = (value: number | null, text: string) => {
    const minimum = parseDays(text)
    if (minimum === null) {
        return true
    }
    return value !== null && value >= minimum
}

const matchesLastViewed = (row: DashboardRow, filters: DashboardFilters) => {
    // undefined: the check does not report views
    if (row.lastViewedDaysAgo === undefined) {
        return true
    }
    if (filters.neverViewedOnly && row.lastViewedDaysAgo !== null) {
        return false
    }
    // Never viewed counts as the oldest, as in sorting
    return atLeast(
        row.lastViewedDaysAgo ?? Number.POSITIVE_INFINITY,
        filters.lastViewed
    )
}

const matches = (row: DashboardRow, filters: DashboardFilters, name: string) =>
    (name === '' || row.name.toLowerCase().includes(name)) &&
    atLeast(row.createdDaysAgo, filters.created) &&
    atLeast(row.lastUpdatedDaysAgo, filters.lastUpdated) &&
    matchesLastViewed(row, filters) &&
    (filters.publicAccess.length === 0 ||
        filters.publicAccess.includes(row.publicAccess ?? 'unknown'))

export const countActiveFilters = (filters: DashboardFilters) =>
    [
        filters.name.trim() !== '',
        filters.created.trim() !== '',
        filters.lastUpdated.trim() !== '',
        filters.lastViewed.trim() !== '' || filters.neverViewedOnly,
        filters.publicAccess.length > 0,
    ].filter(Boolean).length

/** The rows matching every filter; `rows` itself when no filter is set */
export const applyFilters = (
    rows: DashboardRow[],
    filters: DashboardFilters
) => {
    if (countActiveFilters(filters) === 0) {
        return rows
    }
    const name = filters.name.trim().toLowerCase()
    return rows.filter((row) => matches(row, filters, name))
}

/**
 * Drop selected ids that are not in `ids`, so a selection never holds a
 * dashboard the filters hide. Returns `selection` itself when nothing is
 * dropped, so React can skip the update.
 */
export const keepSelected = (
    selection: Record<string, boolean>,
    ids: string[]
) => {
    const listed = new Set(ids)
    const kept = Object.fromEntries(
        Object.entries(selection).filter(
            ([id, selected]) => selected && listed.has(id)
        )
    )
    return Object.keys(kept).length === Object.keys(selection).length
        ? selection
        : kept
}

/**
 * The dashboards to delete: listed rows (those matching the filters) that are
 * selected and not blocked by a push analysis, in table order. The selection
 * can still name rows that a rerun dropped, or that a push analysis now uses.
 */
export const idsToDelete = (
    rows: DashboardRow[],
    selection: Record<string, boolean>
) =>
    rows
        .filter((row) => selection[row.id] && row.pushAnalyses.length === 0)
        .map((row) => row.id)

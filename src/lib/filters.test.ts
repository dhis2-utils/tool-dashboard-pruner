import {
    applyFilters,
    countActiveFilters,
    EMPTY_FILTERS,
    idsToDelete,
    keepSelected,
    daysAreValid,
    parseDays,
} from './filters'
import type { DashboardFilters } from './filters'
import type { DashboardRow } from './types'

const row = (
    id: string,
    overrides: Partial<DashboardRow> = {}
): DashboardRow => ({
    id,
    name: `Dashboard ${id}`,
    createdDaysAgo: 100,
    lastUpdatedDaysAgo: 50,
    publicAccess: 'none',
    pushAnalyses: [],
    ...overrides,
})

const filters = (overrides: Partial<DashboardFilters>): DashboardFilters => ({
    ...EMPTY_FILTERS,
    ...overrides,
})

const ids = (rows: DashboardRow[]) => rows.map((r) => r.id)

describe('parseDays', () => {
    it('reads whole, non-negative numbers of days', () => {
        expect(parseDays('')).toBeNull()
        expect(parseDays('  ')).toBeNull()
        expect(parseDays('0')).toBe(0)
        expect(parseDays(' 365 ')).toBe(365)
    })

    it('rejects anything else', () => {
        expect(parseDays('-1')).toBeNaN()
        expect(parseDays('1.5')).toBeNaN()
        expect(parseDays('abc')).toBeNaN()
    })
})

describe('daysAreValid', () => {
    it('accepts empty and whole numbers, rejects the rest', () => {
        expect(daysAreValid('')).toBe(true)
        expect(daysAreValid('365')).toBe(true)
        expect(daysAreValid('36o')).toBe(false)
    })
})

describe('applyFilters', () => {
    const rows = [
        row('a', { name: 'Malaria Weekly', createdDaysAgo: 10 }),
        row('b', { name: 'ANC overview', createdDaysAgo: 400 }),
        row('c', { name: 'Old malaria', createdDaysAgo: null }),
    ]

    it('returns every row without filters', () => {
        expect(applyFilters(rows, EMPTY_FILTERS)).toBe(rows)
    })

    it('matches names case-insensitively on a substring', () => {
        expect(ids(applyFilters(rows, filters({ name: ' MALARIA ' })))).toEqual(
            ['a', 'c']
        )
    })

    it('keeps rows at least that many days old and drops unknown ages', () => {
        expect(ids(applyFilters(rows, filters({ created: '10' })))).toEqual([
            'a',
            'b',
        ])
        expect(ids(applyFilters(rows, filters({ created: '365' })))).toEqual([
            'b',
        ])
    })

    it('matches nothing for a value that is not a whole number', () => {
        expect(applyFilters(rows, filters({ created: '1e3' }))).toEqual([])
    })

    it('treats never viewed as the oldest', () => {
        const viewed = [
            row('recent', { lastViewedDaysAgo: 30 }),
            row('old', { lastViewedDaysAgo: 800 }),
            row('never', { lastViewedDaysAgo: null }),
        ]
        expect(
            ids(applyFilters(viewed, filters({ lastViewed: '365' })))
        ).toEqual(['old', 'never'])
        expect(
            ids(applyFilters(viewed, filters({ neverViewedOnly: true })))
        ).toEqual(['never'])
    })

    it('ignores last viewed filters when the check does not report views', () => {
        expect(applyFilters(rows, filters({ lastViewed: '10' }))).toEqual(rows)
        expect(applyFilters(rows, filters({ neverViewedOnly: true }))).toEqual(
            rows
        )
    })

    it('matches any of the chosen public access levels', () => {
        const shared = [
            row('edit', { publicAccess: 'edit' }),
            row('view', { publicAccess: 'view' }),
            row('none', { publicAccess: 'none' }),
            row('unknown', { publicAccess: null }),
        ]
        expect(
            ids(
                applyFilters(
                    shared,
                    filters({ publicAccess: ['edit', 'unknown'] })
                )
            )
        ).toEqual(['edit', 'unknown'])
    })

    it('combines filters with AND', () => {
        expect(
            ids(
                applyFilters(
                    rows,
                    filters({
                        name: 'malaria',
                        created: '5',
                    })
                )
            )
        ).toEqual(['a'])
    })
})

describe('countActiveFilters', () => {
    it('counts each column with a filter once', () => {
        expect(countActiveFilters(EMPTY_FILTERS)).toBe(0)
        expect(
            countActiveFilters(
                filters({
                    name: 'x',
                    created: '1',
                    lastViewed: '',
                    neverViewedOnly: true,
                    publicAccess: ['edit'],
                })
            )
        ).toBe(4)
    })
})

describe('keepSelected', () => {
    it('drops ids that are no longer listed', () => {
        expect(
            keepSelected({ a: true, b: true, c: false }, ['b', 'c'])
        ).toEqual({ b: true })
    })

    it('returns the same object when nothing changes', () => {
        const selection = { a: true }
        expect(keepSelected(selection, ['a', 'b'])).toBe(selection)
    })
})

describe('idsToDelete', () => {
    const listed = [
        row('a'),
        row('b'),
        row('blocked', { pushAnalyses: ['Monthly report'] }),
    ]

    it('keeps only selected rows that are listed and can be deleted', () => {
        const selection = { a: true, b: false, blocked: true, gone: true }
        expect(idsToDelete(listed, selection)).toEqual(['a'])
    })

    it('returns nothing without a selection', () => {
        expect(idsToDelete(listed, {})).toEqual([])
    })
})

describe('applyFilters edge cases', () => {
    it('ignores a name of only spaces', () => {
        const rows = [row('a')]
        expect(applyFilters(rows, filters({ name: '   ' }))).toBe(rows)
    })

    it('applies last updated ranges', () => {
        const rows = [
            row('new', { lastUpdatedDaysAgo: 5 }),
            row('old', { lastUpdatedDaysAgo: 900 }),
        ]
        const lastUpdated = '730'
        expect(ids(applyFilters(rows, filters({ lastUpdated })))).toEqual([
            'old',
        ])
    })

    it('combines never viewed only with a number of days', () => {
        const rows = [
            row('old', { lastViewedDaysAgo: 800 }),
            row('never', { lastViewedDaysAgo: null }),
        ]
        expect(
            ids(
                applyFilters(
                    rows,
                    filters({ neverViewedOnly: true, lastViewed: '1000' })
                )
            )
        ).toEqual(['never'])
    })
})

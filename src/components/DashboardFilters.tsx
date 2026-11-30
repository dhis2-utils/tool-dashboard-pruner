import i18n from '@dhis2/d2-i18n'
import {
    Checkbox,
    DataTableCell,
    DataTableRow,
    Input,
    MultiSelect,
    MultiSelectOption,
} from '@dhis2/ui'
import React from 'react'
import styles from './DashboardFilters.module.css'
import { publicAccessLabel } from '@/components/dashboardColumns'
import { daysAreValid } from '@/lib/filters'
import type {
    DashboardFilters as Filters,
    PublicAccessOption,
} from '@/lib/filters'

const PUBLIC_ACCESS_OPTIONS: PublicAccessOption[] = [
    'edit',
    'view',
    'none',
    'unknown',
]

const isPublicAccessOption = (value: string): value is PublicAccessOption =>
    (PUBLIC_ACCESS_OPTIONS as string[]).includes(value)

// Supported at runtime, missing from the type definitions
const ariaLabel = (label: string) => ({ ariaLabel: label }) as object

type DayFilterKey = 'created' | 'lastUpdated' | 'lastViewed'

const DAY_FILTER_TEST_IDS: Record<DayFilterKey, string> = {
    created: 'filter-created',
    lastUpdated: 'filter-last-updated',
    lastViewed: 'filter-last-viewed',
}

interface DaysFilterProps {
    value: string
    onChange: (value: string) => void
    label: string
    dataTest: string
}

// A text input, not a number input: a number input reports text the browser
// cannot parse as empty, which would silently turn the filter off instead of
// showing the error
const DaysFilter = ({ value, onChange, label, dataTest }: DaysFilterProps) => {
    const valid = daysAreValid(value)
    return (
        <div className={styles.days} data-test={dataTest}>
            <Input
                dense
                placeholder={i18n.t('At least')}
                {...ariaLabel(label)}
                value={value}
                error={!valid}
                onChange={(payload) => onChange(payload.value ?? '')}
            />
            <div className={styles.error} aria-live="polite">
                {valid ? '' : i18n.t('Enter a whole number of days')}
            </div>
        </div>
    )
}

interface FilterRowProps {
    columnIds: string[]
    filters: Filters
    onChange: (filters: Filters) => void
}

/** One filter per column, in a row under the column headers */
export const FilterRow = ({ columnIds, filters, onChange }: FilterRowProps) => {
    const set = <K extends keyof Filters>(key: K, value: Filters[K]) =>
        onChange({ ...filters, [key]: value })

    const days = (key: DayFilterKey, label: string) => (
        <DaysFilter
            value={filters[key]}
            onChange={(value) => set(key, value)}
            label={label}
            dataTest={DAY_FILTER_TEST_IDS[key]}
        />
    )

    const filterFor = (columnId: string) => {
        switch (columnId) {
            case 'name':
                return (
                    <div data-test="filter-name">
                        <Input
                            dense
                            placeholder={i18n.t('Name contains')}
                            {...ariaLabel(i18n.t('Name contains'))}
                            value={filters.name}
                            onChange={(payload) =>
                                set('name', payload.value ?? '')
                            }
                        />
                    </div>
                )
            case 'createdDaysAgo':
                return days(
                    'created',
                    i18n.t('Created at least this many days ago')
                )
            case 'lastUpdatedDaysAgo':
                return days(
                    'lastUpdated',
                    i18n.t('Last updated at least this many days ago')
                )
            case 'lastViewedDaysAgo':
                return (
                    <>
                        {days(
                            'lastViewed',
                            i18n.t('Last viewed at least this many days ago')
                        )}
                        <div className={styles.never}>
                            <Checkbox
                                dense
                                label={i18n.t('Never viewed only')}
                                checked={filters.neverViewedOnly}
                                onChange={({ checked }) =>
                                    set('neverViewedOnly', checked)
                                }
                                dataTest="filter-never-viewed"
                            />
                        </div>
                    </>
                )
            case 'publicAccess':
                return (
                    <MultiSelect
                        dense
                        placeholder={i18n.t('Any')}
                        selected={filters.publicAccess}
                        onChange={({ selected }) =>
                            set(
                                'publicAccess',
                                selected.filter(isPublicAccessOption)
                            )
                        }
                        dataTest="filter-public-access"
                    >
                        {PUBLIC_ACCESS_OPTIONS.map((value) => (
                            <MultiSelectOption
                                key={value}
                                value={value}
                                label={publicAccessLabel(
                                    value === 'unknown' ? null : value
                                )}
                            />
                        ))}
                    </MultiSelect>
                )
            default:
                return null
        }
    }

    return (
        <DataTableRow dataTest="filter-row">
            {columnIds.map((id) => (
                <DataTableCell key={id} className={styles.cell}>
                    {filterFor(id)}
                </DataTableCell>
            ))}
        </DataTableRow>
    )
}

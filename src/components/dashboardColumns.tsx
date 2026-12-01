import i18n from '@dhis2/d2-i18n'
import { Button, Checkbox } from '@dhis2/ui'
import { createColumnHelper } from '@tanstack/react-table'
import type { HeaderContext, Row, Table } from '@tanstack/react-table'
import React from 'react'
import styles from './DashboardTable.module.css'
import type { PublicAccessOption } from '@/lib/filters'
import type { DashboardRow, PublicAccess } from '@/lib/types'

const columnHelper = createColumnHelper<DashboardRow>()

export const publicAccessLabel = (access: PublicAccess | null) => {
    const labels: Record<PublicAccessOption, string> = {
        edit: i18n.t('Public (can edit)'),
        view: i18n.t('Public (can view)'),
        none: i18n.t('Not public'),
        unknown: i18n.t('Unknown'),
    }
    return labels[access ?? 'unknown']
}

const daysCell = (days: number | null | undefined, emptyLabel: string) =>
    days === null || days === undefined ? (
        <span className={styles.muted}>{emptyLabel}</span>
    ) : (
        days
    )

// Sort missing values ("never viewed", "unknown") as the oldest
const daysSortingFn = (
    a: Row<DashboardRow>,
    b: Row<DashboardRow>,
    columnId: string
) => {
    const av = a.getValue<number | null>(columnId) ?? Number.POSITIVE_INFINITY
    const bv = b.getValue<number | null>(columnId) ?? Number.POSITIVE_INFINITY
    if (av === bv) {
        return 0
    }
    return av < bv ? -1 : 1
}

/** Every row the table holds (all pages) that can be selected */
export const selectableRows = (table: Table<DashboardRow>) =>
    table.getCoreRowModel().rows.filter((r) => r.getCanSelect())

/** Replace the selection with every selectable row, on all pages */
export const selectAllMatching = (table: Table<DashboardRow>) =>
    table.setRowSelection(
        Object.fromEntries(selectableRows(table).map((r) => [r.id, true]))
    )

interface ColumnOptions {
    showLastViewed: boolean
    isRefreshing: boolean
    dashboardUrl: (id: string) => string
    onDelete: (id: string) => void
}

const SelectAllHeader = ({
    table,
    isRefreshing,
}: HeaderContext<DashboardRow, unknown> & { isRefreshing: boolean }) => {
    // The current page only. Selecting every page is a separate, explicit
    // action ("Select all N matching" above the table), which shows how many
    // dashboards it selects. Rows blocked by a push analysis cannot be
    // selected.
    const selectable = table.getRowModel().rows.filter((r) => r.getCanSelect())
    const selectedCount = selectable.filter((r) => r.getIsSelected()).length
    return (
        <Checkbox
            dense
            dataTest="select-all"
            disabled={isRefreshing || selectable.length === 0}
            label={
                <span className={styles.srOnly}>
                    {i18n.t('Select all dashboards on this page')}
                </span>
            }
            checked={
                selectable.length > 0 && selectedCount === selectable.length
            }
            indeterminate={
                selectedCount > 0 && selectedCount < selectable.length
            }
            onChange={({ checked }) =>
                table.setRowSelection((selection) => ({
                    ...selection,
                    ...Object.fromEntries(
                        selectable.map((r) => [r.id, checked])
                    ),
                }))
            }
        />
    )
}

const SelectCell = ({
    row,
    isRefreshing,
}: {
    row: Row<DashboardRow>
    isRefreshing: boolean
}) => (
    <Checkbox
        dense
        dataTest="select-row"
        disabled={isRefreshing || !row.getCanSelect()}
        label={
            <span className={styles.srOnly}>
                {i18n.t('Select {{name}}', {
                    name: row.original.name,
                    interpolation: { escapeValue: false },
                })}
            </span>
        }
        checked={row.getIsSelected()}
        onChange={({ checked }) => row.toggleSelected(checked)}
    />
)

const NameCell = ({ row }: { row: DashboardRow }) => (
    <>
        {row.name}
        {row.pushAnalyses.length > 0 && (
            <div className={styles.blocked} data-test="push-analysis-note">
                {i18n.t(
                    'Used by push analysis {{names}}. Delete the push analysis first.',
                    {
                        names: row.pushAnalyses.join(', '),
                        interpolation: { escapeValue: false },
                    }
                )}
            </div>
        )}
    </>
)

const ActionsCell = ({
    row,
    isRefreshing,
    dashboardUrl,
    onDelete,
}: { row: DashboardRow } & Omit<ColumnOptions, 'showLastViewed'>) => (
    <div className={styles.actions}>
        <a
            href={dashboardUrl(row.id)}
            target="_blank"
            rel="noreferrer"
            aria-label={i18n.t('Open {{name}} in the Dashboard app', {
                name: row.name,
                interpolation: { escapeValue: false },
            })}
        >
            {i18n.t('Open')}
        </a>
        <Button
            small
            secondary
            dataTest="delete-row"
            disabled={isRefreshing || row.pushAnalyses.length > 0}
            aria-label={i18n.t('Delete {{name}}', {
                name: row.name,
                interpolation: { escapeValue: false },
            })}
            onClick={() => onDelete(row.id)}
        >
            {i18n.t('Delete')}
        </Button>
    </div>
)

// Built outside the component, so the cell renderers are stable functions
// and not components defined during render
export const buildColumns = ({
    showLastViewed,
    isRefreshing,
    dashboardUrl,
    onDelete,
}: ColumnOptions) => [
    columnHelper.display({
        id: 'select',
        enableSorting: false,
        header: (context) => (
            <SelectAllHeader {...context} isRefreshing={isRefreshing} />
        ),
        cell: ({ row }) => <SelectCell row={row} isRefreshing={isRefreshing} />,
    }),
    columnHelper.accessor('name', {
        header: i18n.t('Dashboard'),
        cell: ({ row }) => <NameCell row={row.original} />,
    }),
    columnHelper.accessor('createdDaysAgo', {
        header: i18n.t('Created (days ago)'),
        cell: (info) => daysCell(info.getValue(), i18n.t('Unknown')),
        sortingFn: daysSortingFn,
    }),
    columnHelper.accessor('lastUpdatedDaysAgo', {
        header: i18n.t('Last updated (days ago)'),
        cell: (info) => daysCell(info.getValue(), i18n.t('Unknown')),
        sortingFn: daysSortingFn,
    }),
    ...(showLastViewed
        ? [
              columnHelper.accessor('lastViewedDaysAgo', {
                  header: i18n.t('Last viewed (days ago)'),
                  cell: (info) => daysCell(info.getValue(), i18n.t('Never')),
                  sortingFn: daysSortingFn,
              }),
          ]
        : []),
    columnHelper.accessor('publicAccess', {
        header: i18n.t('Public access'),
        cell: (info) => publicAccessLabel(info.getValue()),
    }),
    columnHelper.display({
        id: 'actions',
        enableSorting: false,
        header: i18n.t('Actions'),
        cell: ({ row }) => (
            <ActionsCell
                row={row.original}
                isRefreshing={isRefreshing}
                dashboardUrl={dashboardUrl}
                onDelete={onDelete}
            />
        ),
    }),
]

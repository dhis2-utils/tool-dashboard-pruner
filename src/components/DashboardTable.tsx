import { useAlert, useConfig } from '@dhis2/app-runtime'
import i18n from '@dhis2/d2-i18n'
import {
    Button,
    CircularLoader,
    DataTable,
    DataTableBody,
    DataTableCell,
    DataTableColumnHeader,
    DataTableFoot,
    DataTableHead,
    DataTableRow,
    Pagination,
} from '@dhis2/ui'
import { useQueryClient } from '@tanstack/react-query'
import {
    flexRender,
    getCoreRowModel,
    getPaginationRowModel,
    getSortedRowModel,
    useReactTable,
} from '@tanstack/react-table'
import type {
    Column,
    RowSelectionState,
    SortingState,
    Table,
} from '@tanstack/react-table'
import React, { useEffect, useMemo, useState } from 'react'
import styles from './DashboardTable.module.css'
import {
    buildColumns,
    selectAllMatching,
    selectableRows,
} from '@/components/dashboardColumns'
import { FilterRow } from '@/components/DashboardFilters'
import { DeleteDashboardsModal } from '@/components/DeleteDashboardsModal'
import { DASHBOARDS_QUERY_KEY } from '@/hooks/useDashboards'
import type { DeleteResult } from '@/hooks/useDeleteDashboards'
import { INTEGRITY_CHECK_QUERY_KEY } from '@/hooks/useIntegrityCheck'
import { CHECK_NOT_VIEWED } from '@/lib/checks'
import type { CheckCode } from '@/lib/checks'
import {
    applyFilters,
    countActiveFilters,
    EMPTY_FILTERS,
    idsToDelete,
    keepSelected,
} from '@/lib/filters'
import type { DashboardFilters as Filters } from '@/lib/filters'
import type { DashboardRow } from '@/lib/types'

const PAGE_SIZE = 50

const useDashboardUrl = () => {
    const { baseUrl } = useConfig()
    return useMemo(() => {
        const root = new URL(baseUrl, window.location.href).href.replace(
            /\/?$/,
            '/'
        )
        return (id: string) => `${root}dhis-web-dashboard/#/${id}`
    }, [baseUrl])
}

const getSortDirection = (column: Column<DashboardRow>) =>
    column.getIsSorted() || 'default'

const useDeleteFeedback = (onDeleted: () => void) => {
    const queryClient = useQueryClient()
    const { show: showAlert } = useAlert(
        ({ message }: { message: string }) => message,
        ({ critical }: { critical?: boolean }) =>
            critical ? { critical: true } : { success: true }
    )

    return (result: DeleteResult) => {
        if (result.failed.length === 0) {
            showAlert({
                message:
                    result.deleted.length === 1
                        ? i18n.t('1 dashboard deleted')
                        : i18n.t('{{n}} dashboards deleted', {
                              n: result.deleted.length,
                          }),
            })
        } else {
            const errors = [...new Set(result.failed.map((f) => f.message))]
            showAlert({
                critical: true,
                message: i18n.t(
                    '{{deleted}} deleted and {{failed}} failed, still selected ({{errors}})',
                    {
                        deleted: result.deleted.length,
                        failed: result.failed.length,
                        errors: errors.join('; '),
                        interpolation: { escapeValue: false },
                    }
                ),
            })
        }
        queryClient.invalidateQueries({ queryKey: DASHBOARDS_QUERY_KEY })
        // The other check's cached result may list the deleted dashboards
        // too: rerun it when it is shown next (this one reruns right away)
        queryClient.invalidateQueries({
            queryKey: [INTEGRITY_CHECK_QUERY_KEY],
            refetchType: 'none',
        })
        onDeleted()
    }
}

const matchCountLabel = (
    isFiltered: boolean,
    matching: number,
    total: number
) => {
    if (isFiltered) {
        return i18n.t('{{matching}} of {{total}} dashboards match', {
            matching,
            total,
        })
    }
    return total === 1
        ? i18n.t('1 dashboard')
        : i18n.t('{{total}} dashboards', { total })
}

interface SelectionBarProps {
    table: Table<DashboardRow>
    totalCount: number
    matchingCount: number
    selectedIds: string[]
    isFiltered: boolean
    isRefreshing: boolean
    onClearFilters: () => void
    onDeleteSelected: () => void
}

const SelectionBar = ({
    table,
    totalCount,
    matchingCount,
    selectedIds,
    isFiltered,
    isRefreshing,
    onClearFilters,
    onDeleteSelected,
}: SelectionBarProps) => {
    const selectable = selectableRows(table)
    const selectedCount = selectedIds.length
    return (
        <div className={styles.toolbar}>
            <span className={styles.counts} data-test="match-count">
                {matchCountLabel(isFiltered, matchingCount, totalCount)}
            </span>
            {selectedCount > 0 && (
                <span className={styles.counts} data-test="selected-count">
                    {i18n.t('{{n}} selected', { n: selectedCount })}
                </span>
            )}
            {selectable.length > selectedCount && (
                <Button
                    small
                    secondary
                    disabled={isRefreshing}
                    onClick={() => selectAllMatching(table)}
                    dataTest="select-all-matching"
                >
                    {isFiltered
                        ? i18n.t('Select all {{n}} matching', {
                              n: selectable.length,
                          })
                        : i18n.t('Select all {{n}}', { n: selectable.length })}
                </Button>
            )}
            {selectedCount > 0 && (
                <Button
                    small
                    secondary
                    disabled={isRefreshing}
                    onClick={() => table.resetRowSelection(true)}
                    dataTest="clear-selection"
                >
                    {i18n.t('Clear selection')}
                </Button>
            )}
            {isFiltered && (
                <Button
                    small
                    secondary
                    onClick={onClearFilters}
                    dataTest="clear-filters"
                >
                    {i18n.t('Clear filters')}
                </Button>
            )}
            {isRefreshing && (
                <output className={styles.refreshing}>
                    <CircularLoader extrasmall />
                    {i18n.t('Updating results…')}
                </output>
            )}
            <span className={styles.spacer} />
            <Button
                destructive
                disabled={selectedCount === 0 || isRefreshing}
                onClick={onDeleteSelected}
                dataTest="delete-selected"
            >
                {selectedCount === 0
                    ? i18n.t('Delete selected')
                    : i18n.t('Delete selected ({{n}})', { n: selectedCount })}
            </Button>
        </div>
    )
}

interface TableHeaderProps {
    table: Table<DashboardRow>
    filters: Filters
    onFiltersChange: (filters: Filters) => void
}

const TableHeader = ({ table, filters, onFiltersChange }: TableHeaderProps) => (
    <DataTableHead>
        {table.getHeaderGroups().map((headerGroup) => (
            <DataTableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                    <DataTableColumnHeader
                        key={header.id}
                        {...(header.column.getCanSort()
                            ? {
                                  sortDirection: getSortDirection(
                                      header.column
                                  ),
                                  sortIconTitle: i18n.t('Sort'),
                                  onSortIconClick: () =>
                                      header.column.toggleSorting(),
                              }
                            : {})}
                    >
                        {flexRender(
                            header.column.columnDef.header,
                            header.getContext()
                        )}
                    </DataTableColumnHeader>
                ))}
            </DataTableRow>
        ))}
        <FilterRow
            columnIds={table.getVisibleLeafColumns().map((c) => c.id)}
            filters={filters}
            onChange={onFiltersChange}
        />
    </DataTableHead>
)

const TableRows = ({
    table,
    emptyLabel,
}: {
    table: Table<DashboardRow>
    emptyLabel: string
}) => {
    const visibleRows = table.getRowModel().rows
    if (visibleRows.length === 0) {
        return (
            <DataTableRow>
                <DataTableCell
                    colSpan={String(table.getVisibleLeafColumns().length)}
                    align="center"
                    dataTest="empty-state"
                >
                    {emptyLabel}
                </DataTableCell>
            </DataTableRow>
        )
    }
    return (
        <>
            {visibleRows.map((row) => (
                <DataTableRow
                    key={row.id}
                    selected={row.getIsSelected()}
                    dataTest="dashboard-row"
                >
                    {row.getVisibleCells().map((cell) => (
                        <DataTableCell key={cell.id}>
                            {flexRender(
                                cell.column.columnDef.cell,
                                cell.getContext()
                            )}
                        </DataTableCell>
                    ))}
                </DataTableRow>
            ))}
        </>
    )
}

const TablePagination = ({ table }: { table: Table<DashboardRow> }) => {
    const { pageIndex, pageSize } = table.getState().pagination
    return (
        <DataTableFoot>
            <DataTableRow>
                <DataTableCell
                    colSpan={String(table.getVisibleLeafColumns().length)}
                >
                    <Pagination
                        page={pageIndex + 1}
                        pageSize={pageSize}
                        pageCount={table.getPageCount()}
                        total={table.getCoreRowModel().rows.length}
                        onPageChange={(page: number) =>
                            table.setPageIndex(page - 1)
                        }
                        onPageSizeChange={(size: number) =>
                            table.setPageSize(size)
                        }
                    />
                </DataTableCell>
            </DataTableRow>
        </DataTableFoot>
    )
}

interface DashboardTableProps {
    rows: DashboardRow[]
    check: CheckCode
    isRefreshing: boolean
    onDeleted: () => void
}

export const DashboardTable = ({
    rows,
    check,
    isRefreshing,
    onDeleted,
}: DashboardTableProps) => {
    const dashboardUrl = useDashboardUrl()
    const showLastViewed = check === CHECK_NOT_VIEWED
    const [sorting, setSorting] = useState<SortingState>([
        {
            id: showLastViewed ? 'lastViewedDaysAgo' : 'createdDaysAgo',
            desc: true,
        },
    ])
    const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS)
    const [rowSelection, setRowSelection] = useState<RowSelectionState>({})
    const [pendingDelete, setPendingDelete] = useState<string[] | null>(null)

    const matchingRows = useMemo(
        () => applyFilters(rows, filters),
        [rows, filters]
    )
    const activeFilterCount = countActiveFilters(filters)

    // The selection never holds a dashboard that is not listed: one that a
    // filter hides, or that a rerun of the check dropped. Otherwise it could
    // come back selected, unseen, when it is listed again.
    useEffect(() => {
        const ids = matchingRows.map((row) => row.id)
        setRowSelection((selection) => keepSelected(selection, ids))
    }, [matchingRows])

    const columns = useMemo(
        () =>
            buildColumns({
                showLastViewed,
                isRefreshing,
                dashboardUrl,
                onDelete: (id) => setPendingDelete([id]),
            }),
        [showLastViewed, isRefreshing, dashboardUrl]
    )

    // oxlint-disable-next-line react/incompatible-library -- the app does not use the React Compiler
    const table = useReactTable({
        data: matchingRows,
        columns,
        state: { sorting, rowSelection },
        initialState: { pagination: { pageIndex: 0, pageSize: PAGE_SIZE } },
        getRowId: (row) => row.id,
        enableRowSelection: (row) => row.original.pushAnalyses.length === 0,
        onSortingChange: setSorting,
        onRowSelectionChange: setRowSelection,
        getCoreRowModel: getCoreRowModel(),
        getSortedRowModel: getSortedRowModel(),
        getPaginationRowModel: getPaginationRowModel(),
        autoResetPageIndex: true,
    })

    // Checked again here, as the selection is pruned only after a render
    const selectedIds = idsToDelete(matchingRows, rowSelection)

    const showDeleteFeedback = useDeleteFeedback(onDeleted)
    const handleDeleteDone = (result: DeleteResult) => {
        setPendingDelete(null)
        // Keep failed (and untouched) rows selected so they can be retried
        const deleted = new Set(result.deleted)
        setRowSelection((selection) =>
            Object.fromEntries(
                Object.entries(selection).filter(([id]) => !deleted.has(id))
            )
        )
        showDeleteFeedback(result)
    }

    const namesById = new Map(rows.map((r) => [r.id, r.name]))
    const emptyLabel =
        rows.length === 0
            ? i18n.t('No dashboards found by this check')
            : i18n.t('No dashboards match the filters')

    return (
        <>
            <SelectionBar
                table={table}
                totalCount={rows.length}
                matchingCount={matchingRows.length}
                selectedIds={selectedIds}
                isFiltered={activeFilterCount > 0}
                isRefreshing={isRefreshing}
                onClearFilters={() => setFilters(EMPTY_FILTERS)}
                onDeleteSelected={() => setPendingDelete(selectedIds)}
            />
            <DataTable dataTest="dashboard-table">
                <TableHeader
                    table={table}
                    filters={filters}
                    onFiltersChange={setFilters}
                />
                <DataTableBody>
                    <TableRows table={table} emptyLabel={emptyLabel} />
                </DataTableBody>
                {matchingRows.length > 0 && <TablePagination table={table} />}
            </DataTable>
            {pendingDelete && (
                <DeleteDashboardsModal
                    ids={pendingDelete}
                    names={pendingDelete.map((id) => namesById.get(id) ?? id)}
                    onCancel={() => setPendingDelete(null)}
                    onDone={handleDeleteDone}
                />
            )}
        </>
    )
}

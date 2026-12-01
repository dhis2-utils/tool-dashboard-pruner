import { useDataEngine } from '@dhis2/app-runtime'
import i18n from '@dhis2/d2-i18n'
import { useMutation } from '@tanstack/react-query'

const MAX_CONCURRENT_DELETES = 5

// Up to 2.42 the server answers with the raw constraint violation when a
// push analysis still uses the dashboard
const describeError = (error: unknown) => {
    const message = (error as Error)?.message ?? String(error)
    return /pushanalysis/i.test(message)
        ? i18n.t('used by a push analysis; delete the push analysis first')
        : message
}

export interface DeleteFailure {
    id: string
    message: string
}
export interface DeleteResult {
    deleted: string[]
    failed: DeleteFailure[]
}

interface UseDeleteDashboardsOptions {
    onProgress?: (done: number) => void
    onSettled?: (result: DeleteResult) => void
}

export const useDeleteDashboards = ({
    onProgress,
    onSettled,
}: UseDeleteDashboardsOptions = {}) => {
    const engine = useDataEngine()

    const deleteAll = async (ids: string[]): Promise<DeleteResult> => {
        const result: DeleteResult = { deleted: [], failed: [] }
        const queue = [...ids]

        const worker = async () => {
            for (let id = queue.shift(); id; id = queue.shift()) {
                try {
                    // oxlint-disable-next-line no-await-in-loop -- each worker sends one request at a time, capping concurrency
                    await engine.mutate({
                        resource: 'dashboards',
                        id,
                        type: 'delete',
                    })
                    result.deleted.push(id)
                } catch (error) {
                    result.failed.push({
                        id,
                        message: describeError(error),
                    })
                }
                onProgress?.(result.deleted.length + result.failed.length)
            }
        }

        await Promise.all(
            Array.from(
                { length: Math.min(MAX_CONCURRENT_DELETES, ids.length) },
                worker
            )
        )
        return result
    }

    const { mutate, isLoading } = useMutation<DeleteResult, Error, string[]>(
        deleteAll,
        { onSuccess: onSettled }
    )

    return { deleteDashboards: mutate, isDeleting: isLoading }
}

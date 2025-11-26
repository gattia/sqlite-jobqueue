import os
import json
from datetime import datetime
import traceback
from sqjobqueue import get_next_queue_item, mark_item_as_completed, add_item_to_table


os.environ['LOC_SDF_CACHE'] = '/dataNAS/people/aagatti/projects/deepsdf_femur/cache' # SET THIS LATER FOR CACHEING DATA

from recon_utils import load_model, get_recon_results


RUN_NAME = '647_nsm_femur_v0.0.1'
CHECKPOINT_EPOCH = 2000

FOLDER_SAVED_CHECKPOINTS = '/dataNAS/people/aagatti/projects/nsm_femur/training_run_files/experiment_results'
FOLDER_SAVE = '/dataNAS/people/aagatti/projects/OAI_DESS/fit_nsm/results'
# FOLDER_QUEUES = '/dataNAS/people/aagatti/projects/nsm_femur/generate_shapes/queues'
PATH_DB = '/dataNAS/people/aagatti/projects/OAI_DESS/fit_nsm/queues/fit_nsm_femur_bone_and_cartilage_baseline_queue_Apr.16.2025.db'
TABLE_PREFIX = 'nsm_fitting'
LOG_FILENAME = 'recon_log.txt'

# Path model weights
path_model_state = os.path.join(FOLDER_SAVED_CHECKPOINTS, RUN_NAME, 'model', f'{CHECKPOINT_EPOCH}.pth')

# Path model Config
path_model_config = os.path.join(FOLDER_SAVED_CHECKPOINTS, RUN_NAME, 'model_params_config.json')

# LOAD CONFIG
with open(path_model_config, 'r') as f:
    model_config = json.load(f)

model = load_model(model_config, path_model_state, model_type='triplanar')


FOLDER_MESHES = '/dataNAS/people/aagatti/projects/OAI_DESS/meshes'

# Get path(s) to the first set of data/meshes
visit_subject_id = None
# Run while loop that gets the next set of paths to reconstruct
while visit_subject_id != 'empty':
    visit_subject_id = get_next_queue_item(
        db_path=PATH_DB,
        todo_table=f'{TABLE_PREFIX}_todo',
        in_progress_table=f'{TABLE_PREFIX}_inprogress',
    )

    if visit_subject_id in ('empty', None):
        continue
    
    # unpack visit and subject_id
    visit, subject_id = visit_subject_id.split('_')
    
    # make sure that the folders to save the results exist
    folder_save = os.path.join(FOLDER_SAVE, RUN_NAME, f'{CHECKPOINT_EPOCH}', visit)
    for subfolder in ['fem_meshes', 'fem_cart_meshes', 'recon_results', 'latents']:
        path_subfolder = os.path.join(folder_save, subfolder)
        if not os.path.exists(path_subfolder):
            os.makedirs(path_subfolder)
    
    # iterate over both legs (sides)
    for side in ['LEFT', 'RIGHT']:
        list_filenames = [
            f'{subject_id}_{side}_femur.vtk',
            f'{subject_id}_{side}_femur_cart.vtk',
        ]
        
        # make sure use the flipped mesh for the left leg.
        # if side == 'LEFT':
        #     list_filenames = [x.replace('.vtk', '_flipped.vtk') for x in list_filenames]
        
        # check to make sure both files exist
        mesh_paths = [os.path.join(FOLDER_MESHES, visit, subject_id, x) for x in list_filenames]
        print(mesh_paths)
        if not all([os.path.exists(x) for x in mesh_paths]):
            print(f'Warning: one of the files does not exist for {subject_id} {side}')
            # add to the queue list of no data
            add_item_to_table(
                db_path=PATH_DB,
                table=f'{TABLE_PREFIX}_no_data',
                item=f"{subject_id}_{side}_{visit}"
            )
            continue
        
        try:
            get_recon_results(
                model, 
                mesh_paths, 
                model_config, 
                folder_save, 
                subject_id, 
                side,
                clip_top=True
            )
        except Exception as e:
            with open(os.path.join(folder_save, LOG_FILENAME), 'a') as file_obj:
                # If there is an error while doing the analysis then: 
                # Add time of error, log where in the for loops we were & error occured
                # and log the traceback to that file so that the cause of the error(s)
                # can be identified & fixed. 
                file_obj.write('\n')
                file_obj.write('\n' + datetime.now().strftime('%b/%d/%Y %H:%M:%S'))
                file_obj.write(f'\nError with Participant:\t{subject_id}\n\tSide:\t{side}\n\tMesh Paths:\t{mesh_paths}\n')
                file_obj.write('\n\n\tError log:\t{}'.format('\t\t\t'.join(traceback.format_exc(chain=True).splitlines(True))))
            
            # ADD to the queue list of errors
            add_item_to_table(
                db_path=PATH_DB,
                table=f'{TABLE_PREFIX}_failed',
                item=f"{subject_id}_{side}_{visit}"
            )
            
    mark_item_as_completed(
        db_path=PATH_DB,
        item=visit_subject_id,
        in_progress_table=f'{TABLE_PREFIX}_inprogress',
        completed_tables=f'{TABLE_PREFIX}_done' 
    )   
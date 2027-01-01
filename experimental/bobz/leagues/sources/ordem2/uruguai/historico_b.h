/* Same checked records and career/user lookup as the portable Mod Studio
   state file. Kind 4 is ignored by pre-expansion readers. Different
   histories under the same user/year never silently select another save. */
static int auf_season_store(int year,auf_season_row_t* rows,int save)
{
    const char* path=state_path();
    uint32_t user=state_user();
    if(!path || !user)return 0;
    HANDLE f=state_open(path,save);
    if(!f)return 0;
    state_rec_t wanted={0},record,found={0};
    wanted.user=user;wanted.gdate=year*365;wanted.kind=4;wanted.reg=AUF_B_REG;wanted.n=2*AUF_B_SIZE;
    if(save) {
        for(int i=0;i<AUF_B_SIZE;i++) {
            unsigned j=i;
            while(j && wanted.club[2*j-2]>rows[i].id) {
                wanted.club[2*j]=wanted.club[2*j-2]; wanted.club[2*j+1]=wanted.club[2*j-1];j--;
            }
            wanted.club[2*j]=rows[i].id; wanted.club[2*j+1]=((uint32_t)rows[i].points<<16)|rows[i].games;
        }
        wanted.check=state_check(&wanted);
    }
    DWORD bytes=0;
    int unique=0,valid=0;
    while(ReadFile(f,&record,sizeof record,&bytes,NULL)) {
        if(bytes!=sizeof record){valid=bytes==0;break;}
        if(record.user!=user || record.kind!=4 || record.reg!=AUF_B_REG || record.n!=wanted.n ||
           record.gdate!=wanted.gdate || record.check!=state_check(&record))continue;
        if(save && !memcmp(&wanted,&record,sizeof record)){CloseHandle(f);return 1;}
        if(!unique){found=record;unique=1;}
        else if(memcmp(found.club,record.club,sizeof found.club))unique=2;
    }
    if(save && valid)valid=WriteFile(f,&wanted,sizeof wanted,&bytes,NULL) && bytes==sizeof wanted && FlushFileBuffers(f);
    CloseHandle(f);
    if(save)return valid;
    if(!valid || unique!=1)return 0;
    for(int i=0;i<AUF_B_SIZE;i++)rows[i]=(auf_season_row_t){found.club[2*i],found.club[2*i+1]>>16,(uint16_t)found.club[2*i+1]};
    return 1;
}

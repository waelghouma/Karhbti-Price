import { TestBed } from '@angular/core/testing';

import { Karhabti } from './karhabti';

describe('Karhabti', () => {
  let service: Karhabti;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(Karhabti);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
